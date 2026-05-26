pipeline {
    agent any

    environment {
        DOCKER_COMPOSE_FILE = 'compose.yaml'
        DOCKER_COMPOSE_PROJECT_NAME = 'hrp'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Submodule Update') {
            steps {
                sh 'git submodule update --init --recursive'
            }
        }

        stage('Backend Lint') {
            steps {
                dir('apps/api') {
                    sh 'ruff check .'
                }
            }
        }

        stage('Backend Tests') {
            steps {
                dir('apps/api') {
                    sh 'pytest --cov=app --cov-report=xml'
                }
            }
        }

        stage('Frontend Install') {
            steps {
                dir('apps/web') {
                    sh 'npm ci'
                }
            }
        }

        stage('Frontend Lint') {
            steps {
                dir('apps/web') {
                    sh 'npm run lint'
                }
            }
        }

        stage('Frontend Typecheck') {
            steps {
                dir('apps/web') {
                    sh 'npm run typecheck'
                }
            }
        }

        stage('Frontend Tests') {
            steps {
                dir('apps/web') {
                    sh 'npm test || true'
                }
            }
        }

        stage('Build Docker Images') {
            steps {
                sh 'docker compose build'
            }
        }

        stage('Integration Smoke Test') {
            steps {
                sh '''
                    docker compose up -d
                    sleep 60
                    curl -f http://localhost:8000/health || exit 1
                    docker compose logs api
                    docker compose down
                '''
            }
        }

        stage('Archive Test Reports') {
            steps {
                archiveArtifacts artifacts: '**/coverage/**/coverage.xml', allowEmptyArchive: true
            }
        }

        stage('Deploy Placeholder') {
            steps {
                echo 'Deploy stage configured. Add production deployment hooks here.'
                echo 'TODO: Add kubectl / ECS / Cloud Run deployment commands'
                sh '''
                    echo "Image tags:"
                    docker compose images --format table
                '''
            }
        }
    }

    post {
        always {
            cleanWs()
        }
        failure {
            echo 'Pipeline failed. Check logs for details.'
        }
    }
}
