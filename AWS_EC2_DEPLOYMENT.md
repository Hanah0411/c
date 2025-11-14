# AWS EC2 Deployment Guide - Step by Step

## Prerequisites
- SSH key: `C:\Users\utm22\Downloads\c.pem`
- Instance IP: `18.217.86.172`
- Username: `ubuntu`
- Project path: `C:\Users\utm22\Downloads\c`

---

## Step 1: Set SSH Key Permissions (Windows)

In Cursor terminal, run:

```powershell
# Set correct permissions for SSH key (Windows)
icacls "C:\Users\utm22\Downloads\c.pem" /inheritance:r
icacls "C:\Users\utm22\Downloads\c.pem" /grant:r "%USERNAME%:R"
```

**OR** if using Git Bash or WSL:

```bash
chmod 400 /c/Users/utm22/Downloads/c.pem
```

---

## Step 2: Test SSH Connection

```bash
ssh -i "C:\Users\utm22\Downloads\c.pem" ubuntu@18.217.86.172
```

If connection successful, you'll see the EC2 prompt. Type `exit` to return.

---

## Step 3: Upload Project to EC2

### Option A: Using SCP (Recommended for Windows)

```powershell
# Upload entire project directory
scp -i "C:\Users\utm22\Downloads\c.pem" -r "C:\Users\utm22\Downloads\c" ubuntu@18.217.86.172:/home/ubuntu/app
```

### Option B: Using SCP with Git Bash/WSL

```bash
scp -i /c/Users/utm22/Downloads/c.pem -r /c/Users/utm22/Downloads/c ubuntu@18.217.86.172:/home/ubuntu/app
```

**Note**: This will create `/home/ubuntu/app/c` on the server. We'll move it in the next step.

---

## Step 4: Connect to EC2 and Prepare Environment

```bash
ssh -i "C:\Users\utm22\Downloads\c.pem" ubuntu@18.217.86.172
```

Once connected, run these commands:

```bash
# Move project to correct location
sudo mv /home/ubuntu/app/c/* /home/ubuntu/app/
sudo rm -rf /home/ubuntu/app/c
cd /home/ubuntu/app

# Update system packages
sudo apt update && sudo apt upgrade -y

# Install Python 3.10+ and pip
sudo apt install -y python3.10 python3.10-venv python3-pip

# Install system dependencies
sudo apt install -y build-essential gcc g++ curl

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install project dependencies
pip install -r requirements.txt

# Verify installation
python --version
pip list
```

---

## Step 5: Detect Application Type and Create Startup Script

Based on your project structure, you have:
- **FastAPI** (app/api/main.py) - Port 8000
- **Dash Dashboard** (app/dashboard/app.py) - Port 8050

Create startup scripts:

```bash
# Create startup script for API
cat > start_api.sh << 'EOF'
#!/bin/bash
cd /home/ubuntu/app
source venv/bin/activate
python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000
EOF

# Create startup script for Dashboard
cat > start_dashboard.sh << 'EOF'
#!/bin/bash
cd /home/ubuntu/app
source venv/bin/activate
python app/dashboard/app.py
EOF

# Make scripts executable
chmod +x start_api.sh start_dashboard.sh
```

---

## Step 6: Initialize Database and Verify Model

```bash
# Activate venv
source venv/bin/activate

# Initialize database
python -c "from app.database import init_database; init_database(); print('Database initialized')"

# Verify model exists
ls -lh models/decision_tree_model.pkl

# Verify data exists
ls -lh data/raw/bank.csv
```

---

## Step 7: Run Application with tmux (Persistent Sessions)

### Create tmux sessions:

```bash
# Start API in tmux session
tmux new-session -d -s api 'cd /home/ubuntu/app && source venv/bin/activate && python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000'

# Start Dashboard in tmux session
tmux new-session -d -s dashboard 'cd /home/ubuntu/app && source venv/bin/activate && python app/dashboard/app.py'
```

### Useful tmux commands:

```bash
# List all sessions
tmux ls

# Attach to API session
tmux attach-session -t api

# Attach to Dashboard session
tmux attach-session -t dashboard

# Detach from session (press Ctrl+B, then D)

# Kill a session
tmux kill-session -t api
tmux kill-session -t dashboard

# View logs in session
tmux capture-pane -t api -p
```

---

## Step 8: Configure AWS Security Group

You need to open these ports in AWS Console:

1. **Port 8000** (FastAPI) - TCP
2. **Port 8050** (Dash Dashboard) - TCP
3. **Port 22** (SSH) - TCP (should already be open)

### Steps in AWS Console:

1. Go to **EC2 Dashboard** → **Security Groups**
2. Select your instance's security group
3. Click **Edit inbound rules**
4. Add rules:
   - **Type**: Custom TCP
   - **Port**: 8000
   - **Source**: 0.0.0.0/0 (or your IP for security)
   - **Description**: FastAPI
   
   - **Type**: Custom TCP
   - **Port**: 8050
   - **Source**: 0.0.0.0/0 (or your IP for security)
   - **Description**: Dash Dashboard

5. Click **Save rules**

---

## Step 9: Verify Deployment

### From your local machine:

```bash
# Test API health endpoint
curl http://18.217.86.172:8000/health

# Test API root
curl http://18.217.86.172:8000/

# Test Dashboard (should return HTML)
curl http://18.217.86.172:8050/
```

### Access in browser:

- **API**: http://18.217.86.172:8000
- **API Docs**: http://18.217.86.172:8000/docs
- **Dashboard**: http://18.217.86.172:8050

---

## Step 10: Create Systemd Service (Optional - Auto-start on reboot)

For production, create systemd services:

```bash
# Create API service
sudo nano /etc/systemd/system/banking-ml-api.service
```

Paste:

```ini
[Unit]
Description=Banking ML API Service
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/app
Environment="PATH=/home/ubuntu/app/venv/bin"
ExecStart=/home/ubuntu/app/venv/bin/python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Create Dashboard service
sudo nano /etc/systemd/system/banking-ml-dashboard.service
```

Paste:

```ini
[Unit]
Description=Banking ML Dashboard Service
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/app
Environment="PATH=/home/ubuntu/app/venv/bin"
ExecStart=/home/ubuntu/app/venv/bin/python app/dashboard/app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable services:

```bash
sudo systemctl daemon-reload
sudo systemctl enable banking-ml-api
sudo systemctl enable banking-ml-dashboard
sudo systemctl start banking-ml-api
sudo systemctl start banking-ml-dashboard

# Check status
sudo systemctl status banking-ml-api
sudo systemctl status banking-ml-dashboard
```

---

## Troubleshooting

### Check if services are running:

```bash
# Check tmux sessions
tmux ls

# Check processes
ps aux | grep python

# Check ports
sudo netstat -tlnp | grep -E '8000|8050'

# Check logs
tail -f logs/training.log
```

### Restart services:

```bash
# Restart API
tmux kill-session -t api
tmux new-session -d -s api 'cd /home/ubuntu/app && source venv/bin/activate && python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000'

# Restart Dashboard
tmux kill-session -t dashboard
tmux new-session -d -s dashboard 'cd /home/ubuntu/app && source venv/bin/activate && python app/dashboard/app.py'
```

### View application logs:

```bash
# API logs (if using systemd)
sudo journalctl -u banking-ml-api -f

# Dashboard logs (if using systemd)
sudo journalctl -u banking-ml-dashboard -f

# Or check tmux session output
tmux capture-pane -t api -p
tmux capture-pane -t dashboard -p
```

---

## Quick Reference Commands

### Connect to EC2:
```bash
ssh -i "C:\Users\utm22\Downloads\c.pem" ubuntu@18.217.86.172
```

### Upload project:
```powershell
scp -i "C:\Users\utm22\Downloads\c.pem" -r "C:\Users\utm22\Downloads\c" ubuntu@18.217.86.172:/home/ubuntu/app
```

### Start services:
```bash
tmux new-session -d -s api 'cd /home/ubuntu/app && source venv/bin/activate && python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000'
tmux new-session -d -s dashboard 'cd /home/ubuntu/app && source venv/bin/activate && python app/dashboard/app.py'
```

### Access URLs:
- API: http://18.217.86.172:8000
- Dashboard: http://18.217.86.172:8050

---

**Status**: Ready for deployment! Follow steps 1-9 in order.

