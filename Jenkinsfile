pipeline {
    agent any

    stages {

        stage('Récupération du code') {
            steps {
                echo 'Clonage du dépôt...'
            }
        }

        stage('Build Docker') {
            steps {
                echo 'Construction de l image Docker...'
                sh 'cd /root/tp2-devops && docker build -t inptic-app:latest ./app'
            }
        }

        stage('Déploiement') {
            steps {
                echo 'Lancement via docker-compose...'
                sh 'cd /root/tp2-devops && docker compose down || true'
                sh 'cd /root/tp2-devops && docker compose up -d'
            }
        }

        stage('Validation') {
            steps {
                echo 'Test de santé...'
                sh 'sleep 5 && curl -f http://localhost:5000/ || exit 1'
            }
        }
    }

    post {
        success {
            echo 'Déploiement réussi !'
        }
        failure {
            echo 'Échec du pipeline.'
        }
    }
}
