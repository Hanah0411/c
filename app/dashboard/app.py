"""Dash Dashboard for Banking ML Monitoring."""
import sys
from pathlib import Path

# Add parent directory to path to allow imports
current_dir = Path(__file__).resolve().parent
project_root = current_dir.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import dash
from dash import dcc, html, Input, Output, State, callback
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import plotly.express as px
import pandas as pd
import requests
import json
from datetime import datetime
import logging
from typing import Dict, Any
import numpy as np
from sklearn.metrics import confusion_matrix, roc_curve, auc

from app.config import settings
from app.models.decision_tree import BankingDecisionTree

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Dash app
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    title="Banking ML Dashboard"
)

# API URL
API_URL = settings.API_URL

# Load data from CSV
def load_data():
    """Load data from CSV file."""
    try:
        csv_path = settings.RAW_DATA_DIR / 'bank.csv'
        if csv_path.exists():
            df = pd.read_csv(csv_path, sep=',')
            logger.info(f"Loaded {len(df)} rows from CSV")
            return df
        else:
            logger.warning(f"CSV file not found: {csv_path}")
            return pd.DataFrame()
    except Exception as e:
        logger.error(f"Error loading CSV: {e}")
        return pd.DataFrame()

# Load model and metrics
def load_model_metrics():
    """Load model and metrics (use saved metrics for faster startup)."""
    try:
        model = None
        metrics = {}
        
        # Try to load saved metrics first (faster)
        metrics_path = settings.MODELS_DIR / 'model_metrics.json'
        if metrics_path.exists():
            try:
                with open(metrics_path, 'r') as f:
                    saved_metrics = json.load(f)
                    metrics.update(saved_metrics)
                    logger.info("Loaded saved metrics from JSON")
            except Exception as e:
                logger.warning(f"Could not load saved metrics: {e}")
        
        # Load model
        if settings.MODEL_PATH.exists():
            model = BankingDecisionTree.load()
            logger.info("Model loaded successfully")
            
            # If we don't have predictions/probabilities, calculate on a sample
            if 'predictions' not in metrics or not metrics.get('predictions'):
                try:
                    df = load_data()
                    if not df.empty:
                        target_col = 'deposit' if 'deposit' in df.columns else 'y'
                        if target_col in df.columns:
                            # Use a sample for faster calculation
                            df_sample = df.sample(n=min(1000, len(df)), random_state=42)
                            X_sample = df_sample.drop(target_col, axis=1)
                            y_sample = df_sample[target_col]
                            
                            predictions = model.predict(X_sample)
                            probabilities = model.predict_proba(X_sample)
                            
                            # Encode target if needed
                            if y_sample.dtype == 'object':
                                from sklearn.preprocessing import LabelEncoder
                                le = LabelEncoder()
                                y_encoded = le.fit_transform(y_sample)
                            else:
                                y_encoded = y_sample.values
                            
                            metrics['predictions'] = predictions.tolist()
                            metrics['probabilities'] = probabilities[:, 1].tolist()
                            metrics['y_true'] = y_encoded.tolist()
                            logger.info("Calculated metrics on sample data")
                except Exception as e:
                    logger.warning(f"Could not calculate sample metrics: {e}")
        else:
            logger.warning("Model file not found")
            
        return model, metrics
    except Exception as e:
        logger.error(f"Error loading model metrics: {e}")
        return None, {}

# Load data and model on startup (with error handling)
try:
    df_data = load_data()
    model, metrics = load_model_metrics()
    if not metrics:
        metrics = {}
except Exception as e:
    logger.error(f"Error loading data/model on startup: {e}")
    df_data = pd.DataFrame()
    model = None
    metrics = {}

# Layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("Banking ML Campaign Prediction Dashboard", 
                   className="text-center mb-4"),
            html.Hr()
        ])
    ]),
    
    # Metrics Cards
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Accuracy", className="card-title"),
                    html.H2(id="metric-accuracy", className="text-primary"),
                ])
            ], className="mb-3")
        ], width=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Precision", className="card-title"),
                    html.H2(id="metric-precision", className="text-success"),
                ])
            ], className="mb-3")
        ], width=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Recall", className="card-title"),
                    html.H2(id="metric-recall", className="text-info"),
                ])
            ], className="mb-3")
        ], width=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("F1-Score", className="card-title"),
                    html.H2(id="metric-f1", className="text-warning"),
                ])
            ], className="mb-3")
        ], width=3),
    ]),
    
    # Prediction Form Section
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Make a Prediction - Bank Offer Acceptance"),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("Age", html_for="age-input"),
                            dbc.Input(id="age-input", type="number", min=18, max=100, value=30, placeholder="Enter age")
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Job", html_for="job-input"),
                            dcc.Dropdown(
                                id="job-input",
                                options=[
                                    {'label': 'Admin', 'value': 'admin.'},
                                    {'label': 'Blue-collar', 'value': 'blue-collar'},
                                    {'label': 'Entrepreneur', 'value': 'entrepreneur'},
                                    {'label': 'Housemaid', 'value': 'housemaid'},
                                    {'label': 'Management', 'value': 'management'},
                                    {'label': 'Retired', 'value': 'retired'},
                                    {'label': 'Self-employed', 'value': 'self-employed'},
                                    {'label': 'Services', 'value': 'services'},
                                    {'label': 'Student', 'value': 'student'},
                                    {'label': 'Technician', 'value': 'technician'},
                                    {'label': 'Unemployed', 'value': 'unemployed'},
                                    {'label': 'Unknown', 'value': 'unknown'}
                                ],
                                value='admin.',
                                placeholder="Select job"
                            )
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Marital Status", html_for="marital-input"),
                            dcc.Dropdown(
                                id="marital-input",
                                options=[
                                    {'label': 'Divorced', 'value': 'divorced'},
                                    {'label': 'Married', 'value': 'married'},
                                    {'label': 'Single', 'value': 'single'}
                                ],
                                value='married',
                                placeholder="Select marital status"
                            )
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Education", html_for="education-input"),
                            dcc.Dropdown(
                                id="education-input",
                                options=[
                                    {'label': 'Primary', 'value': 'primary'},
                                    {'label': 'Secondary', 'value': 'secondary'},
                                    {'label': 'Tertiary', 'value': 'tertiary'},
                                    {'label': 'Unknown', 'value': 'unknown'}
                                ],
                                value='secondary',
                                placeholder="Select education"
                            )
                        ], width=3),
                    ], className="mb-3"),
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("Default", html_for="default-input"),
                            dbc.RadioItems(
                                id="default-input",
                                options=[
                                    {'label': 'No', 'value': 'no'},
                                    {'label': 'Yes', 'value': 'yes'}
                                ],
                                value='no',
                                inline=True
                            )
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Balance", html_for="balance-input"),
                            dbc.Input(id="balance-input", type="number", value=0, placeholder="Enter balance")
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Housing Loan", html_for="housing-input"),
                            dbc.RadioItems(
                                id="housing-input",
                                options=[
                                    {'label': 'No', 'value': 'no'},
                                    {'label': 'Yes', 'value': 'yes'}
                                ],
                                value='no',
                                inline=True
                            )
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Personal Loan", html_for="loan-input"),
                            dbc.RadioItems(
                                id="loan-input",
                                options=[
                                    {'label': 'No', 'value': 'no'},
                                    {'label': 'Yes', 'value': 'yes'}
                                ],
                                value='no',
                                inline=True
                            )
                        ], width=3),
                    ], className="mb-3"),
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("Contact Type", html_for="contact-input"),
                            dcc.Dropdown(
                                id="contact-input",
                                options=[
                                    {'label': 'Cellular', 'value': 'cellular'},
                                    {'label': 'Telephone', 'value': 'telephone'},
                                    {'label': 'Unknown', 'value': 'unknown'}
                                ],
                                value='unknown',
                                placeholder="Select contact type"
                            )
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Day", html_for="day-input"),
                            dbc.Input(id="day-input", type="number", min=1, max=31, value=5, placeholder="Day of month")
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Month", html_for="month-input"),
                            dcc.Dropdown(
                                id="month-input",
                                options=[
                                    {'label': 'Jan', 'value': 'jan'},
                                    {'label': 'Feb', 'value': 'feb'},
                                    {'label': 'Mar', 'value': 'mar'},
                                    {'label': 'Apr', 'value': 'apr'},
                                    {'label': 'May', 'value': 'may'},
                                    {'label': 'Jun', 'value': 'jun'},
                                    {'label': 'Jul', 'value': 'jul'},
                                    {'label': 'Aug', 'value': 'aug'},
                                    {'label': 'Sep', 'value': 'sep'},
                                    {'label': 'Oct', 'value': 'oct'},
                                    {'label': 'Nov', 'value': 'nov'},
                                    {'label': 'Dec', 'value': 'dec'}
                                ],
                                value='may',
                                placeholder="Select month"
                            )
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Duration (seconds)", html_for="duration-input"),
                            dbc.Input(id="duration-input", type="number", min=0, value=1000, placeholder="Duration")
                        ], width=3),
                    ], className="mb-3"),
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("Campaign", html_for="campaign-input"),
                            dbc.Input(id="campaign-input", type="number", min=1, value=1, placeholder="Number of contacts")
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Pdays", html_for="pdays-input"),
                            dbc.Input(id="pdays-input", type="number", value=-1, placeholder="Days since last contact")
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Previous", html_for="previous-input"),
                            dbc.Input(id="previous-input", type="number", min=0, value=0, placeholder="Previous contacts")
                        ], width=3),
                        dbc.Col([
                            dbc.Label("Previous Outcome", html_for="poutcome-input"),
                            dcc.Dropdown(
                                id="poutcome-input",
                                options=[
                                    {'label': 'Failure', 'value': 'failure'},
                                    {'label': 'Nonexistent', 'value': 'nonexistent'},
                                    {'label': 'Success', 'value': 'success'},
                                    {'label': 'Unknown', 'value': 'unknown'}
                                ],
                                value='unknown',
                                placeholder="Select previous outcome"
                            )
                        ], width=3),
                    ], className="mb-3"),
                    dbc.Row([
                        dbc.Col([
                            dbc.Button("Submit Prediction", id="submit-button", color="primary", size="lg", className="w-100")
                        ], width=12)
                    ]),
                    html.Hr(),
                    # Prediction Result Display
                    dbc.Alert(id="prediction-result", is_open=False, dismissable=True, className="mt-3")
                ])
            ])
        ], width=12)
    ], className="mt-4"),
    
    # Charts Row 1
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Data Distribution by Deposit"),
                dbc.CardBody([
                    dcc.Graph(id="deposit-distribution")
                ])
            ])
        ], width=6),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Confusion Matrix"),
                dbc.CardBody([
                    dcc.Graph(id="confusion-matrix")
                ])
            ])
        ], width=6),
    ], className="mt-4"),
    
    # Charts Row 2
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("ROC Curve"),
                dbc.CardBody([
                    dcc.Graph(id="roc-curve")
                ])
            ])
        ], width=6),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Feature Importance"),
                dbc.CardBody([
                    dcc.Graph(id="feature-importance")
                ])
            ])
        ], width=6),
    ], className="mt-4"),
    
    # Charts Row 3
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Age Distribution by Deposit"),
                dbc.CardBody([
                    dcc.Graph(id="age-distribution")
                ])
            ])
        ], width=6),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Job Distribution by Deposit"),
                dbc.CardBody([
                    dcc.Graph(id="job-distribution")
                ])
            ])
        ], width=6),
    ], className="mt-4"),
    
    # Charts Row 4
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Prediction Distribution"),
                dbc.CardBody([
                    dcc.Graph(id="prediction-distribution")
                ])
            ])
        ], width=6),
        dbc.Col([
            dbc.Card([
                dbc.CardHeader("Balance vs Deposit"),
                dbc.CardBody([
                    dcc.Graph(id="balance-deposit")
                ])
            ])
        ], width=6),
    ], className="mt-4"),
    
    # Auto-refresh interval
    dcc.Interval(
        id='interval-component',
        interval=60*1000,  # Update every 60 seconds
        n_intervals=0
    ),
    
    # Store for metrics
    dcc.Store(id='metrics-store', data=metrics)
    
], fluid=True)


# Callbacks
@callback(
    [Output('metric-accuracy', 'children'),
     Output('metric-precision', 'children'),
     Output('metric-recall', 'children'),
     Output('metric-f1', 'children')],
    [Input('interval-component', 'n_intervals'),
     Input('metrics-store', 'data')]
)
def update_metrics(n, metrics_data):
    """Update metric cards."""
    try:
        metrics_dict = metrics_data or {}
        
        accuracy = f"{metrics_dict.get('accuracy', 0):.2%}"
        precision = f"{metrics_dict.get('precision', 0):.2%}"
        recall = f"{metrics_dict.get('recall', 0):.2%}"
        f1 = f"{metrics_dict.get('f1_score', 0):.2%}"
        
        return accuracy, precision, recall, f1
    except Exception as e:
        logger.error(f"Error updating metrics: {e}")
        return "N/A", "N/A", "N/A", "N/A"


@callback(
    Output('deposit-distribution', 'figure'),
    [Input('interval-component', 'n_intervals')]
)
def update_deposit_distribution(n):
    """Update deposit distribution chart."""
    try:
        if df_data.empty:
            return go.Figure()
        
        target_col = 'deposit' if 'deposit' in df_data.columns else 'y'
        if target_col not in df_data.columns:
            return go.Figure()
        
        deposit_counts = df_data[target_col].value_counts()
        
        fig = go.Figure(data=go.Bar(
            x=deposit_counts.index,
            y=deposit_counts.values,
            marker_color=['#dc3545', '#28a745']
        ))
        
        fig.update_layout(
            title="Deposit Distribution",
            xaxis_title="Deposit",
            yaxis_title="Count"
        )
        
        return fig
    except Exception as e:
        logger.error(f"Error updating deposit distribution: {e}")
        return go.Figure()


@callback(
    Output('confusion-matrix', 'figure'),
    [Input('interval-component', 'n_intervals'),
     Input('metrics-store', 'data')]
)
def update_confusion_matrix(n, metrics_data):
    """Update confusion matrix."""
    try:
        metrics_dict = metrics_data or {}
        cm = metrics_dict.get('confusion_matrix', [[0, 0], [0, 0]])
        
        fig = go.Figure(data=go.Heatmap(
            z=cm,
            x=['Predicted No', 'Predicted Yes'],
            y=['Actual No', 'Actual Yes'],
            colorscale='Blues',
            text=cm,
            texttemplate='%{text}',
            textfont={"size": 16},
            colorbar=dict(title="Count")
        ))
        
        fig.update_layout(
            title="Confusion Matrix",
            xaxis_title="Predicted",
            yaxis_title="Actual"
        )
        
        return fig
    except Exception as e:
        logger.error(f"Error updating confusion matrix: {e}")
        return go.Figure()


@callback(
    Output('roc-curve', 'figure'),
    [Input('interval-component', 'n_intervals'),
     Input('metrics-store', 'data')]
)
def update_roc_curve(n, metrics_data):
    """Update ROC curve."""
    try:
        metrics_dict = metrics_data or {}
        y_true = metrics_dict.get('y_true', [])
        probabilities = metrics_dict.get('probabilities', [])
        
        if not y_true or not probabilities:
            return go.Figure()
        
        fpr, tpr, _ = roc_curve(y_true, probabilities)
        roc_auc = auc(fpr, tpr)
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=fpr,
            y=tpr,
            mode='lines',
            name=f'ROC Curve (AUC = {roc_auc:.3f})',
            line=dict(width=2)
        ))
        fig.add_trace(go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode='lines',
            name='Random Classifier',
            line=dict(dash='dash', color='red')
        ))
        
        fig.update_layout(
            title=f"ROC Curve (AUC = {roc_auc:.3f})",
            xaxis_title="False Positive Rate",
            yaxis_title="True Positive Rate"
        )
        
        return fig
    except Exception as e:
        logger.error(f"Error updating ROC curve: {e}")
        return go.Figure()


@callback(
    Output('feature-importance', 'figure'),
    [Input('interval-component', 'n_intervals')]
)
def update_feature_importance(n):
    """Update feature importance chart."""
    try:
        if model is None or not model.is_trained:
            return go.Figure()
        
        feature_importance = model.get_feature_importance()
        
        # Sort by importance
        sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        features = [f[0] for f in sorted_features[:15]]
        importances = [f[1] for f in sorted_features[:15]]
        
        fig = go.Figure(data=go.Bar(
            x=importances,
            y=features,
            orientation='h'
        ))
        
        fig.update_layout(
            title="Top 15 Feature Importance",
            xaxis_title="Importance",
            yaxis_title="Feature"
        )
        
        return fig
    except Exception as e:
        logger.error(f"Error updating feature importance: {e}")
        return go.Figure()


@callback(
    Output('age-distribution', 'figure'),
    [Input('interval-component', 'n_intervals')]
)
def update_age_distribution(n):
    """Update age distribution by deposit."""
    try:
        if df_data.empty:
            return go.Figure()
        
        target_col = 'deposit' if 'deposit' in df_data.columns else 'y'
        if target_col not in df_data.columns or 'age' not in df_data.columns:
            return go.Figure()
        
        fig = px.histogram(
            df_data, 
            x='age', 
            color=target_col,
            nbins=30,
            title="Age Distribution by Deposit",
            labels={'age': 'Age', 'count': 'Count'}
        )
        
        return fig
    except Exception as e:
        logger.error(f"Error updating age distribution: {e}")
        return go.Figure()


@callback(
    Output('job-distribution', 'figure'),
    [Input('interval-component', 'n_intervals')]
)
def update_job_distribution(n):
    """Update job distribution by deposit."""
    try:
        if df_data.empty:
            return go.Figure()
        
        target_col = 'deposit' if 'deposit' in df_data.columns else 'y'
        if target_col not in df_data.columns or 'job' not in df_data.columns:
            return go.Figure()
        
        job_deposit = pd.crosstab(df_data['job'], df_data[target_col])
        job_deposit_pct = job_deposit.div(job_deposit.sum(axis=1), axis=0) * 100
        
        fig = go.Figure()
        for col in job_deposit_pct.columns:
            fig.add_trace(go.Bar(
                x=job_deposit_pct.index,
                y=job_deposit_pct[col],
                name=str(col)
            ))
        
        fig.update_layout(
            title="Job Distribution by Deposit (%)",
            xaxis_title="Job",
            yaxis_title="Percentage",
            barmode='stack'
        )
        
        return fig
    except Exception as e:
        logger.error(f"Error updating job distribution: {e}")
        return go.Figure()


@callback(
    Output('prediction-distribution', 'figure'),
    [Input('interval-component', 'n_intervals'),
     Input('metrics-store', 'data')]
)
def update_prediction_distribution(n, metrics_data):
    """Update prediction distribution chart."""
    try:
        metrics_dict = metrics_data or {}
        predictions = metrics_dict.get('predictions', [])
        
        if not predictions:
            return go.Figure()
        
        pred_counts = pd.Series(predictions).value_counts().sort_index()
        labels = ['No', 'Yes']
        
        fig = go.Figure(data=go.Bar(
            x=[labels[int(i)] for i in pred_counts.index],
            y=pred_counts.values,
            marker_color=['#dc3545', '#28a745']
        ))
        
        fig.update_layout(
            title="Prediction Distribution",
            xaxis_title="Prediction",
            yaxis_title="Count"
        )
        
        return fig
    except Exception as e:
        logger.error(f"Error updating prediction distribution: {e}")
        return go.Figure()


@callback(
    Output('balance-deposit', 'figure'),
    [Input('interval-component', 'n_intervals')]
)
def update_balance_deposit(n):
    """Update balance vs deposit chart."""
    try:
        if df_data.empty:
            return go.Figure()
        
        target_col = 'deposit' if 'deposit' in df_data.columns else 'y'
        if target_col not in df_data.columns or 'balance' not in df_data.columns:
            return go.Figure()
        
        # Remove outliers for better visualization
        df_clean = df_data[(df_data['balance'] >= df_data['balance'].quantile(0.01)) & 
                          (df_data['balance'] <= df_data['balance'].quantile(0.99))]
        
        fig = px.box(
            df_clean,
            x=target_col,
            y='balance',
            title="Balance Distribution by Deposit",
            labels={'balance': 'Balance', target_col: 'Deposit'}
        )
        
        return fig
    except Exception as e:
        logger.error(f"Error updating balance deposit: {e}")
        return go.Figure()


# Prediction Form Callback
@callback(
    [Output('prediction-result', 'children'),
     Output('prediction-result', 'is_open'),
     Output('prediction-result', 'color')],
    [Input('submit-button', 'n_clicks')],
    [State('age-input', 'value'),
     State('job-input', 'value'),
     State('marital-input', 'value'),
     State('education-input', 'value'),
     State('default-input', 'value'),
     State('balance-input', 'value'),
     State('housing-input', 'value'),
     State('loan-input', 'value'),
     State('contact-input', 'value'),
     State('day-input', 'value'),
     State('month-input', 'value'),
     State('duration-input', 'value'),
     State('campaign-input', 'value'),
     State('pdays-input', 'value'),
     State('previous-input', 'value'),
     State('poutcome-input', 'value')]
)
def submit_prediction(n_clicks, age, job, marital, education, default, balance,
                      housing, loan, contact, day, month, duration, campaign,
                      pdays, previous, poutcome):
    """Handle prediction form submission."""
    if n_clicks is None or n_clicks == 0:
        return "", False, "info"
    
    # Validate required fields
    if not all([age, job, marital, education, contact, month, duration, campaign]):
        return "Please fill in all required fields!", True, "danger"
    
    try:
        # Prepare request data
        prediction_data = {
            'age': int(age) if age else 30,
            'job': job or 'admin.',
            'marital': marital or 'married',
            'education': education or 'secondary',
            'default': default or 'no',
            'balance': float(balance) if balance else 0,
            'housing': housing or 'no',
            'loan': loan or 'no',
            'contact': contact or 'unknown',
            'day': int(day) if day else 5,
            'month': month or 'may',
            'duration': int(duration) if duration else 1000,
            'campaign': int(campaign) if campaign else 1,
            'pdays': int(pdays) if pdays else -1,
            'previous': int(previous) if previous else 0,
            'poutcome': poutcome or 'unknown'
        }
        
        # Make API request
        api_url = f"{API_URL}/predict"
        response = requests.post(api_url, json=prediction_data, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            prediction = result['prediction']
            probability = result['probability']
            confidence = result['confidence']
            
            # Format result message
            prediction_text = "YES - Client will accept the offer" if prediction == 1 else "NO - Client will not accept the offer"
            color = "success" if prediction == 1 else "warning"
            
            message = html.Div([
                html.H5("Prediction Result", className="mb-2"),
                html.P([
                    html.Strong("Prediction: "), prediction_text
                ], className="mb-1"),
                html.P([
                    html.Strong("Probability: "), f"{probability:.2%}"
                ], className="mb-1"),
                html.P([
                    html.Strong("Confidence: "), confidence.upper()
                ], className="mb-0")
            ])
            
            return message, True, color
        else:
            error_msg = response.json().get('detail', 'Prediction failed')
            return f"Error: {error_msg}", True, "danger"
            
    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed: {e}")
        return f"Error connecting to API: {str(e)}", True, "danger"
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        return f"Error: {str(e)}", True, "danger"


if __name__ == '__main__':
    # Ensure we're in the right directory context
    import os
    os.chdir(project_root)
    
    # Use app.run() instead of app.run_server() for newer Dash versions
    app.run(
        host=settings.DASHBOARD_HOST,
        port=settings.DASHBOARD_PORT,
        debug=settings.DEBUG
    )
