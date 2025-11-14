# Quick Deployment Commands - Copy & Paste

## From Cursor Terminal (Windows)

### 1. Set SSH Key Permissions
```powershell
icacls "C:\Users\utm22\Downloads\c.pem" /inheritance:r
icacls "C:\Users\utm22\Downloads\c.pem" /grant:r "%USERNAME%:R"
```

### 2. Test SSH Connection
```bash
ssh -i "C:\Users\utm22\Downloads\c.pem" ubuntu@18.217.86.172
```
(If successful, type `exit` to return)

### 3. Upload Project
```powershell
scp -i "C:\Users\utm22\Downloads\c.pem" -r "C:\Users\utm22\Downloads\c" ubuntu@18.217.86.172:/home/ubuntu/app
```

### 4. Connect and Deploy
```bash
ssh -i "C:\Users\utm22\Downloads\c.pem" ubuntu@18.217.86.172
```

Then run these commands on the server:

```bash
# Move files to correct location
sudo mv /home/ubuntu/app/c/* /home/ubuntu/app/ 2>/dev/null || true
sudo rm -rf /home/ubuntu/app/c 2>/dev/null || true
cd /home/ubuntu/app

# Upload and run deployment script
# (Or run commands manually from AWS_EC2_DEPLOYMENT.md)

# Quick manual deployment:
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3.10 python3.10-venv python3-pip build-essential gcc g++ curl
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python -c "from app.database import init_database; init_database(); print('DB initialized')"

# Start services
tmux new-session -d -s api 'cd /home/ubuntu/app && source venv/bin/activate && python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000'
tmux new-session -d -s dashboard 'cd /home/ubuntu/app && source venv/bin/activate && python app/dashboard/app.py'

# Verify
tmux ls
curl http://localhost:8000/health
```

### 5. Configure AWS Security Group
Open ports:
- **8000** (TCP) - FastAPI
- **8050** (TCP) - Dash Dashboard

### 6. Access Your Application
- API: http://18.217.86.172:8000
- Dashboard: http://18.217.86.172:8050

---

## Useful Commands After Deployment

### View running services
```bash
tmux ls
ps aux | grep python
```

### View logs
```bash
tmux attach-session -t api
tmux attach-session -t dashboard
# Press Ctrl+B then D to detach
```

### Restart services
```bash
tmux kill-session -t api
tmux new-session -d -s api 'cd /home/ubuntu/app && source venv/bin/activate && python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000'

tmux kill-session -t dashboard
tmux new-session -d -s dashboard 'cd /home/ubuntu/app && source venv/bin/activate && python app/dashboard/app.py'
```

