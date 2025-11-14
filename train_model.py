"""Script to train the Banking ML Decision Tree model."""
import pandas as pd
import numpy as np
import logging
from pathlib import Path
import argparse
import sys

from app.config import settings
from app.models.decision_tree import BankingDecisionTree

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(settings.LOGS_DIR / 'training.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def load_data(file_path: Path) -> pd.DataFrame:
    """
    Load banking dataset.
    
    Args:
        file_path: Path to CSV file
        
    Returns:
        Loaded dataframe
    """
    logger.info(f"Loading data from {file_path}")
    
    if not file_path.exists():
        raise FileNotFoundError(f"Data file not found: {file_path}")
    
    # Try different encodings
    encodings = ['utf-8', 'latin-1', 'iso-8859-1']
    df = None
    
    for encoding in encodings:
        try:
            df = pd.read_csv(file_path, encoding=encoding, sep=',')
            logger.info(f"Successfully loaded data with {encoding} encoding")
            break
        except UnicodeDecodeError:
            continue
    
    if df is None:
        raise ValueError("Could not load data with any encoding")
    
    logger.info(f"Data shape: {df.shape}")
    logger.info(f"Columns: {list(df.columns)}")
    
    return df


def prepare_data(df: pd.DataFrame) -> tuple:
    """
    Prepare data for training.
    
    Args:
        df: Raw dataframe
        
    Returns:
        Tuple of (X, y) where X is features and y is target
    """
    logger.info("Preparing data for training...")
    
    # Check if target column exists (try 'deposit' first, then 'y')
    target_col = None
    if 'deposit' in df.columns:
        target_col = 'deposit'
    elif 'y' in df.columns:
        target_col = 'y'
    else:
        raise ValueError("Target column 'deposit' or 'y' not found in data")
    
    # Separate features and target
    X = df.drop(target_col, axis=1)
    y = df[target_col]
    
    logger.info(f"Features shape: {X.shape}")
    logger.info(f"Target distribution:\n{y.value_counts()}")
    
    return X, y


def train_model(X: pd.DataFrame, y: pd.Series, 
                max_depth: int = 10, 
                min_samples_split: int = 20,
                min_samples_leaf: int = 10) -> tuple:
    """
    Train the decision tree model.
    
    Args:
        X: Feature dataframe
        y: Target series
        max_depth: Maximum tree depth
        min_samples_split: Minimum samples to split
        min_samples_leaf: Minimum samples at leaf
        
    Returns:
        Tuple of (trained model, metrics dictionary)
    """
    logger.info("Initializing model...")
    model = BankingDecisionTree(
        max_depth=max_depth,
        min_samples_split=min_samples_split,
        min_samples_leaf=min_samples_leaf,
        random_state=settings.RANDOM_STATE
    )
    
    logger.info("Training model...")
    metrics = model.train(X, y)
    
    # Log metrics
    logger.info("\n" + "="*50)
    logger.info("TRAINING METRICS")
    logger.info("="*50)
    logger.info(f"Train Accuracy: {metrics['train_accuracy']:.4f}")
    logger.info(f"Test Accuracy: {metrics['test_accuracy']:.4f}")
    logger.info(f"Precision: {metrics['precision']:.4f}")
    logger.info(f"Recall: {metrics['recall']:.4f}")
    logger.info(f"F1-Score: {metrics['f1_score']:.4f}")
    logger.info(f"AUC-ROC: {metrics['auc_roc']:.4f}")
    logger.info(f"CV Mean: {metrics['cv_mean']:.4f} (+/- {metrics['cv_std']:.4f})")
    logger.info(f"P-value: {metrics['p_value']:.6f}")
    logger.info(f"95% CI: [{metrics['ci_lower']:.4f}, {metrics['ci_upper']:.4f}]")
    logger.info(f"Hypothesis Accepted: {metrics['hypothesis_accepted']}")
    logger.info("="*50)
    
    return model, metrics


def main():
    """Main training function."""
    parser = argparse.ArgumentParser(description='Train Banking ML Decision Tree Model')
    parser.add_argument(
        '--data',
        type=str,
        default=str(settings.RAW_DATA_DIR / 'bank.csv'),
        help='Path to training data CSV file'
    )
    parser.add_argument(
        '--max-depth',
        type=int,
        default=10,
        help='Maximum tree depth'
    )
    parser.add_argument(
        '--min-samples-split',
        type=int,
        default=20,
        help='Minimum samples to split a node'
    )
    parser.add_argument(
        '--min-samples-leaf',
        type=int,
        default=10,
        help='Minimum samples at a leaf node'
    )
    parser.add_argument(
        '--output',
        type=str,
        default=str(settings.MODEL_PATH),
        help='Output path for trained model'
    )
    
    args = parser.parse_args()
    
    try:
        # Load data
        data_path = Path(args.data)
        df = load_data(data_path)
        
        # Prepare data
        X, y = prepare_data(df)
        
        # Train model (returns model and metrics)
        model, metrics = train_model(
            X, y,
            max_depth=args.max_depth,
            min_samples_split=args.min_samples_split,
            min_samples_leaf=args.min_samples_leaf
        )
        
        # Save model
        output_path = Path(args.output)
        model.save(output_path)
        
        # Save metrics to JSON file for dashboard
        import json
        metrics_path = settings.MODELS_DIR / 'model_metrics.json'
        metrics_dict = {
            'accuracy': metrics['test_accuracy'],
            'precision': metrics['precision'],
            'recall': metrics['recall'],
            'f1_score': metrics['f1_score'],
            'auc_roc': metrics['auc_roc'],
            'confusion_matrix': metrics['confusion_matrix'],
            'train_accuracy': metrics['train_accuracy'],
            'cv_mean': metrics['cv_mean'],
            'cv_std': metrics['cv_std']
        }
        with open(metrics_path, 'w') as f:
            json.dump(metrics_dict, f, indent=2)
        logger.info(f"Metrics saved to: {metrics_path}")
        
        logger.info(f"\nModel training completed successfully!")
        logger.info(f"Model saved to: {output_path}")
        
    except Exception as e:
        logger.error(f"Training failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

