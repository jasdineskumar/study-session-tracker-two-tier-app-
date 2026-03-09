pipeline {
    agent any

    environment {
        IMAGE_NAME = 'studytracker-app'
        // Path where the .env file is stored on the EC2 host.
        // Create this file once: sudo cp .env /opt/studytracker/.env
        ENV_FILE   = '/opt/studytracker/.env'
    }

    stages {
        stage('Clone Repository') {
            steps {
                git branch: 'main',
                    url: 'https://github.com/jasdineskumar/study-session-tracker-two-tier-app-.git'
            }
        }

        stage('Prepare Environment') {
            steps {
                // Copy the server-side .env into the Jenkins workspace so
                // Docker Compose can read it during build and deploy.
                sh "cp ${ENV_FILE} .env"
            }
        }

        stage('Install Test Dependencies') {
            steps {
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install --quiet -r requirements.txt
                '''
            }
        }

        stage('Run Tests') {
            steps {
                sh '''
                    . venv/bin/activate
                    pytest tests/ -v --tb=short
                '''
            }
            post {
                failure {
                    echo 'Tests failed — aborting deployment.'
                }
            }
        }

        stage('Build Docker Image') {
            steps {
                sh "docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} -t ${IMAGE_NAME}:latest ."
            }
        }

        stage('Deploy with Docker Compose') {
            steps {
                sh 'docker compose down || true'
                sh 'docker compose up -d'
            }
        }

        stage('Verify Deployment') {
            steps {
                sh '''
                    for i in $(seq 1 12); do
                        STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/health)
                        if [ "$STATUS" = "200" ]; then
                            echo "Application is healthy"
                            exit 0
                        fi
                        echo "Attempt $i: status $STATUS — waiting 5s..."
                        sleep 5
                    done
                    echo "Health check timed out after 60s"
                    exit 1
                '''
            }
        }
    }

    post {
        success {
            echo "Deployment successful. Build ${BUILD_NUMBER} is live."
        }
        failure {
            sh 'docker compose down || true'
            echo "Pipeline failed. Stack torn down."
        }
        always {
            sh 'rm -rf venv || true'
        }
    }
}
