"""Decision Tree Model for Banking Campaign Prediction."""
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split, cross_val_score, KFold
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report
)
import joblib
from pathlib import Path
import logging
from typing import Tuple, Dict, Any
from scipy import stats

from app.config import settings

logger = logging.getLogger(__name__)


class BankingDecisionTree:
    """Decision Tree model for banking campaign prediction."""
    
    def __init__(self, max_depth: int = 10, min_samples_split: int = 20, 
                 min_samples_leaf: int = 10, random_state: int = 42):
        """
        Initialize the Decision Tree model.
        
        Args:
            max_depth: Maximum depth of the tree
            min_samples_split: Minimum samples required to split a node
            min_samples_leaf: Minimum samples required at a leaf node
            random_state: Random seed for reproducibility
        """
        self.model = DecisionTreeClassifier(
            max_depth=max_depth,
            min_samples_split=min_samples_split,
            min_samples_leaf=min_samples_leaf,
            random_state=random_state,
            class_weight='balanced'  # Handle class imbalance
        )
        self.label_encoders: Dict[str, LabelEncoder] = {}
        self.feature_names: list = []
        self.is_trained: bool = False
        
    def preprocess_data(self, df: pd.DataFrame, is_training: bool = True) -> pd.DataFrame:
        """
        Preprocess the banking dataset.
        
        Args:
            df: Raw dataframe
            is_training: Whether this is training data (to fit encoders)
            
        Returns:
            Preprocessed dataframe
        """
        df = df.copy()
        
        # Numeric columns that should remain numeric
        numeric_cols = ['age', 'balance', 'day', 'duration', 'campaign', 'pdays', 'previous']
        
        # Convert numeric columns to numeric type
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        
        # Handle missing values for non-numeric columns
        df = df.fillna('unknown')
        
        # Categorical columns to encode
        categorical_cols = [
            'job', 'marital', 'education', 'default', 'housing',
            'loan', 'contact', 'month', 'poutcome'
        ]
        
        # Encode categorical variables
        for col in categorical_cols:
            if col in df.columns:
                if is_training:
                    le = LabelEncoder()
                    df[col] = le.fit_transform(df[col].astype(str))
                    self.label_encoders[col] = le
                else:
                    if col in self.label_encoders:
                        # Handle unseen categories
                        df[col] = df[col].astype(str)
                        known_classes = set(self.label_encoders[col].classes_)
                        # Replace unknown values
                        mask = ~df[col].isin(known_classes)
                        if mask.any():
                            if 'unknown' in self.label_encoders[col].classes_:
                                df.loc[mask, col] = 'unknown'
                            else:
                                # Use first known class as default
                                df.loc[mask, col] = self.label_encoders[col].classes_[0]
                        df[col] = self.label_encoders[col].transform(df[col])
                    else:
                        df[col] = 0
        
        # Ensure all columns are numeric (convert any remaining non-numeric)
        for col in df.columns:
            if df[col].dtype == 'object':
                try:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
                except:
                    df[col] = 0
        
        return df
    
    def train(self, X: pd.DataFrame, y: pd.Series) -> Dict[str, Any]:
        """
        Train the decision tree model.
        
        Args:
            X: Feature dataframe
            y: Target series
            
        Returns:
            Dictionary with training metrics
        """
        logger.info("Starting model training...")
        
        # Encode target variable if it's categorical
        y_processed = y.copy()
        if y_processed.dtype == 'object' or y_processed.dtype.name == 'category':
            if 'target' not in self.label_encoders:
                target_le = LabelEncoder()
                y_processed = pd.Series(target_le.fit_transform(y_processed), index=y_processed.index)
                self.label_encoders['target'] = target_le
            else:
                y_processed = pd.Series(self.label_encoders['target'].transform(y_processed), index=y_processed.index)
        
        # Preprocess data
        X_processed = self.preprocess_data(X, is_training=True)
        
        # Remove target column if it exists in X
        if 'deposit' in X_processed.columns:
            X_processed = X_processed.drop('deposit', axis=1)
        if 'y' in X_processed.columns:
            X_processed = X_processed.drop('y', axis=1)
        
        # Store feature names
        self.feature_names = list(X_processed.columns)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_processed, y_processed,
            test_size=settings.TEST_SIZE,
            random_state=settings.RANDOM_STATE,
            stratify=y_processed
        )
        
        # Train model
        self.model.fit(X_train, y_train)
        self.is_trained = True
        
        # Predictions
        y_train_pred = self.model.predict(X_train)
        y_test_pred = self.model.predict(X_test)
        y_test_proba = self.model.predict_proba(X_test)[:, 1]
        
        # Calculate metrics
        train_accuracy = accuracy_score(y_train, y_train_pred)
        test_accuracy = accuracy_score(y_test, y_test_pred)
        precision = precision_score(y_test, y_test_pred, zero_division=0)
        recall = recall_score(y_test, y_test_pred, zero_division=0)
        f1 = f1_score(y_test, y_test_pred, zero_division=0)
        
        # AUC-ROC
        try:
            auc_roc = roc_auc_score(y_test, y_test_proba)
        except:
            auc_roc = 0.0
        
        # Confusion matrix
        cm = confusion_matrix(y_test, y_test_pred)
        
        # Cross-validation
        cv_scores = cross_val_score(
            self.model, X_train, y_train,
            cv=settings.CV_FOLDS,
            scoring='accuracy'
        )
        cv_mean = cv_scores.mean()
        cv_std = cv_scores.std()
        
        # Hypothesis testing (Binomial test for accuracy)
        n_test = len(y_test)
        n_correct = int(test_accuracy * n_test)
        p_value = 1 - stats.binom.cdf(n_correct - 1, n_test, 0.5)
        
        # Confidence interval for accuracy
        z_score = 1.96  # 95% confidence
        se = np.sqrt((test_accuracy * (1 - test_accuracy)) / n_test)
        ci_lower = max(0, test_accuracy - z_score * se)
        ci_upper = min(1, test_accuracy + z_score * se)
        
        metrics = {
            'train_accuracy': float(train_accuracy),
            'test_accuracy': float(test_accuracy),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'auc_roc': float(auc_roc),
            'confusion_matrix': cm.tolist(),
            'cv_mean': float(cv_mean),
            'cv_std': float(cv_std),
            'p_value': float(p_value),
            'ci_lower': float(ci_lower),
            'ci_upper': float(ci_upper),
            'n_samples': int(n_test),
            'hypothesis_accepted': p_value < 0.05 and test_accuracy > 0.5
        }
        
        logger.info(f"Training completed. Test Accuracy: {test_accuracy:.4f}")
        logger.info(f"P-value: {p_value:.4f}, Hypothesis Accepted: {metrics['hypothesis_accepted']}")
        
        return metrics
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Make predictions.
        
        Args:
            X: Feature dataframe
            
        Returns:
            Predictions array
        """
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions")
        
        X_processed = self.preprocess_data(X, is_training=False)
        
        # Ensure same columns as training
        missing_cols = set(self.feature_names) - set(X_processed.columns)
        for col in missing_cols:
            X_processed[col] = 0
        
        X_processed = X_processed[self.feature_names]
        
        return self.model.predict(X_processed)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        Get prediction probabilities.
        
        Args:
            X: Feature dataframe
            
        Returns:
            Probability array
        """
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions")
        
        X_processed = self.preprocess_data(X, is_training=False)
        
        # Ensure same columns as training
        missing_cols = set(self.feature_names) - set(X_processed.columns)
        for col in missing_cols:
            X_processed[col] = 0
        
        X_processed = X_processed[self.feature_names]
        
        return self.model.predict_proba(X_processed)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance scores."""
        if not self.is_trained:
            return {}
        
        importances = self.model.feature_importances_
        return dict(zip(self.feature_names, importances.tolist()))
    
    def save(self, path: Path = None):
        """Save the model to disk."""
        if path is None:
            path = settings.MODEL_PATH
        
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            'model': self.model,
            'label_encoders': self.label_encoders,
            'feature_names': self.feature_names,
            'is_trained': self.is_trained
        }, path)
        logger.info(f"Model saved to {path}")
    
    @classmethod
    def load(cls, path: Path = None):
        """Load the model from disk."""
        if path is None:
            path = settings.MODEL_PATH
        
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {path}")
        
        data = joblib.load(path)
        instance = cls()
        instance.model = data['model']
        instance.label_encoders = data['label_encoders']
        instance.feature_names = data['feature_names']
        instance.is_trained = data['is_trained']
        
        logger.info(f"Model loaded from {path}")
        return instance

