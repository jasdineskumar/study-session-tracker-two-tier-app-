# Study Session Tracker

A two-tier Flask + MySQL web application for logging and reviewing study sessions.
Containerised with Docker, orchestrated with Docker Compose, and deployed via a
Jenkins CI/CD pipeline on AWS EC2.

---

## Features

- Log study sessions: subject, topic, duration, optional notes, date
- View full session history sorted by most recent
- Per-session delete via the UI
- Stats API (`/stats`) — total hours and top subjects
- Health endpoint (`/health`) used by Docker healthcheck

---

## Architecture

```
Browser → Flask / Gunicorn (port 5000) → MySQL 8.0 (port 3306)
                     ↑
             Docker Compose
                     ↑
               Jenkinsfile (CI/CD)
                     ↑
               AWS EC2 host
```

---

## Project Structure

```
├── app.py                   Flask application (5 routes)
├── requirements.txt         Python dependencies
├── Dockerfile               Multi-stage build, non-root user
├── docker-compose.yml       MySQL + Flask services
├── Jenkinsfile              6-stage CI/CD pipeline
├── .env.example             Environment variable template
├── .gitignore
├── .dockerignore
├── sql/
│   └── init.sql             Database schema (auto-run on first boot)
├── templates/
│   ├── base.html            Shared layout
│   └── index.html           Session form + history table
├── static/
│   ├── css/style.css
│   └── js/app.js
└── tests/
    ├── conftest.py
    └── test_app.py
```

---

## Local Setup

### Prerequisites

- Docker and Docker Compose
- Python 3.9+ (for running tests locally)

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd DevOps-Project-Two-Tier-Flask-App
```

### 2. Configure environment variables

```bash
cp .env.example .env
# Edit .env and set real values for all variables
```

### 3. Run with Docker Compose

```bash
docker compose up --build
```

The app will be available at `http://localhost:5000`.

### 4. Run tests locally

```bash
python3 -m venv venv
source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
pytest tests/ -v
```

---

## Environment Variables

| Variable | Description |
|----------|-------------|
| `MYSQL_ROOT_PASSWORD` | MySQL root password |
| `MYSQL_DB` | Database name (`studytracker`) |
| `MYSQL_USER` | Application DB user |
| `MYSQL_PASSWORD` | Application DB user password |
| `SECRET_KEY` | Flask session secret key |

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Main UI (session list + form) |
| POST | `/sessions` | Create a new study session |
| DELETE | `/sessions/<id>` | Delete a session |
| GET | `/health` | Liveness probe (returns JSON) |
| GET | `/stats` | Aggregate stats (returns JSON) |

---

## EC2 Deployment (Jenkins CI/CD)

### 1. Provision an EC2 instance

- **AMI:** Ubuntu Server 22.04 LTS
- **Instance type:** `t2.micro` (free tier) or larger
- **Storage:** 20 GB gp3 (default 8 GB fills up quickly with Docker images)
- **Security group inbound rules:**

| Port | Protocol | Source | Purpose |
|------|----------|--------|---------|
| 22 | TCP | Your IP only | SSH access |
| 8080 | TCP | Your IP only | Jenkins UI |
| 5000 | TCP | 0.0.0.0/0 | Flask application |

> Do **not** open port 3306. MySQL is internal to the Docker network.

### 2. SSH into the instance

```bash
ssh -i your-key.pem ubuntu@<ec2-public-ip>
```

### 3. Install system dependencies

```bash
sudo apt update && sudo apt upgrade -y

# Docker (official install script)
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker ubuntu

# Python 3 + venv (required by Jenkins test stage)
sudo apt install -y python3 python3-venv python3-pip

# Verify
docker --version
python3 --version
```

Log out and back in so the `docker` group takes effect for the `ubuntu` user.

### 4. Install Jenkins

```bash
# Java (Jenkins requires JDK 17+)
sudo apt install -y openjdk-17-jdk

# Add Jenkins apt repository
curl -fsSL https://pkg.jenkins.io/debian-stable/jenkins.io-2023.key \
    | sudo tee /usr/share/keyrings/jenkins-keyring.asc > /dev/null
echo "deb [signed-by=/usr/share/keyrings/jenkins-keyring.asc] \
    https://pkg.jenkins.io/debian-stable binary/" \
    | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null

sudo apt update && sudo apt install -y jenkins
sudo systemctl enable jenkins
sudo systemctl start jenkins

# Grant Jenkins permission to run Docker commands
sudo usermod -aG docker jenkins
sudo systemctl restart jenkins

# Retrieve the initial admin password
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```

Open `http://<ec2-public-ip>:8080` in your browser and complete setup.
Install the **Git** and **Pipeline** plugins when prompted.

### 5. Place the .env file on EC2

The Jenkinsfile reads credentials from `/opt/studytracker/.env` on the host
so the file is never stored in the repository.

```bash
# On EC2, run once
sudo mkdir -p /opt/studytracker
sudo nano /opt/studytracker/.env
```

Paste and fill in real values:

```bash
MYSQL_ROOT_PASSWORD=a-strong-root-password
MYSQL_DB=studytracker
MYSQL_USER=studyapp
MYSQL_PASSWORD=a-strong-app-password
SECRET_KEY=generate-with--python3-c-"import-secrets;print(secrets.token_hex(32))"
```

Generate a real `SECRET_KEY`:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Lock down the file:

```bash
sudo chmod 600 /opt/studytracker/.env
sudo chown jenkins:jenkins /opt/studytracker/.env
```

### 6. Create the Jenkins pipeline job

1. In Jenkins: **New Item → Pipeline → OK**
2. Under **Pipeline → Definition** select **Pipeline script from SCM**
3. Set **SCM** to **Git**, enter **your** repository URL
4. Set **Branch** to `*/main`
5. Set **Script Path** to `Jenkinsfile`
6. Save

> Before saving, edit `Jenkinsfile` and replace the placeholder URL with your own GitHub repo URL.

### 7. Trigger the first build

Click **Build Now**. The pipeline runs 7 stages:

| Stage | What it does |
|-------|-------------|
| Clone Repository | Checks out your code |
| Prepare Environment | Copies `/opt/studytracker/.env` into the workspace |
| Install Test Dependencies | Creates a virtualenv, installs `requirements.txt` |
| Run Tests | Runs `pytest tests/ -v` — blocks deploy if any test fails |
| Build Docker Image | Builds and tags `studytracker-app:latest` and `studytracker-app:<build-number>` |
| Deploy with Docker Compose | Tears down the old stack, starts the new one |
| Verify Deployment | Polls `/health` every 5 s for up to 60 s |

### 8. Access the application

```
http://<ec2-public-ip>:5000
```

### Useful EC2 operations

```bash
# View live container logs
docker logs -f studytracker-app
docker logs -f studytracker-mysql

# Check container health status
docker ps

# Restart the stack manually
docker compose down && docker compose up -d

# Connect to MySQL inside the container (for debugging)
docker exec -it studytracker-mysql mysql -u studyapp -p studytracker
```

---

## Database Schema

```sql
CREATE TABLE study_sessions (
    id            INT UNSIGNED       NOT NULL AUTO_INCREMENT,
    subject       VARCHAR(100)       NOT NULL,
    topic         VARCHAR(200)       NOT NULL,
    duration_mins SMALLINT UNSIGNED  NOT NULL,
    notes         TEXT               NULL,
    session_date  DATE               NOT NULL,
    created_at    TIMESTAMP          NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
);
```

The schema is automatically applied on first container boot via
`sql/init.sql` mounted into MySQL's `docker-entrypoint-initdb.d/`.
