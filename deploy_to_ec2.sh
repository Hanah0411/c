#!/bin/bash
# AWS EC2 Deployment Script
# Run this script on the EC2 instance after uploading the project

set -e  # Exit on error

echo "=========================================="
echo "Banking ML - EC2 Deployment Script"
echo "=========================================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Navigate to project directory
cd /home/ubuntu/app

echo -e "${YELLOW}Step 1: Updating system packages...${NC}"
sudo apt update && sudo apt upgrade -y

echo -e "${YELLOW}Step 2: Installing Python and dependencies...${NC}"
sudo apt install -y python3.10 python3.10-venv python3-pip build-essential gcc g++ curl

echo -e "${YELLOW}Step 3: Creating virtual environment...${NC}"
python3 -m venv venv

echo -e "${YELLOW}Step 4: Activating virtual environment...${NC}"
source venv/bin/activate

echo -e "${YELLOW}Step 5: Upgrading pip...${NC}"
pip install --upgrade pip

echo -e "${YELLOW}Step 6: Installing project dependencies...${NC}"
if [ -f requirements.txt ]; then
    pip install -r requirements.txt
else
    echo "requirements.txt not found, installing common dependencies..."
    pip install pandas numpy scikit-learn fastapi uvicorn dash plotly dash-bootstrap-components scipy joblib requests
fi

echo -e "${YELLOW}Step 7: Initializing database...${NC}"
python -c "from app.database import init_database; init_database(); print('Database initialized')" || echo "Database initialization skipped"

echo -e "${YELLOW}Step 8: Verifying model and data files...${NC}"
if [ -f models/decision_tree_model.pkl ]; then
    echo -e "${GREEN}✓ Model file found${NC}"
else
    echo -e "${YELLOW}⚠ Model file not found. You may need to train the model first.${NC}"
fi

if [ -f data/raw/bank.csv ]; then
    echo -e "${GREEN}✓ Data file found${NC}"
else
    echo -e "${YELLOW}⚠ Data file not found.${NC}"
fi

echo -e "${YELLOW}Step 9: Creating startup scripts...${NC}"

# Create API startup script
cat > start_api.sh << 'EOF'
#!/bin/bash
cd /home/ubuntu/app
source venv/bin/activate
python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000
EOF

# Create Dashboard startup script
cat > start_dashboard.sh << 'EOF'
#!/bin/bash
cd /home/ubuntu/app
source venv/bin/activate
python app/dashboard/app.py
EOF

chmod +x start_api.sh start_dashboard.sh

echo -e "${YELLOW}Step 10: Starting services with tmux...${NC}"

# Kill existing sessions if they exist
tmux kill-session -t api 2>/dev/null || true
tmux kill-session -t dashboard 2>/dev/null || true

# Start API
tmux new-session -d -s api 'cd /home/ubuntu/app && source venv/bin/activate && python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000'

# Wait a moment
sleep 2

# Start Dashboard
tmux new-session -d -s dashboard 'cd /home/ubuntu/app && source venv/bin/activate && python app/dashboard/app.py'

echo -e "${GREEN}=========================================="
echo "Deployment Complete!"
echo "==========================================${NC}"
echo ""
echo "Services started in tmux sessions:"
echo "  - API: tmux attach-session -t api"
echo "  - Dashboard: tmux attach-session -t dashboard"
echo ""
echo "Check status:"
echo "  - tmux ls"
echo "  - ps aux | grep python"
echo ""
echo "Access your application:"
echo "  - API: http://$(curl -s ifconfig.me):8000"
echo "  - Dashboard: http://$(curl -s ifconfig.me):8050"
echo ""
echo -e "${YELLOW}Don't forget to open ports 8000 and 8050 in AWS Security Group!${NC}"

