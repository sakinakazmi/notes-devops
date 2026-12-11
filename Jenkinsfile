// Every push: deploy the app -> run the Selenium tests in Docker -> email the result
// to the author of the pushed commit. No email address is written in this file.
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout()
        timeout(time: 20, unit: 'MINUTES')
    }

    triggers {
        githubPush()
    }

    environment {
        CI_COMPOSE = 'docker-compose.ci.yml'
        PROJECT    = 'notes-ci'
        TEST_REPO  = 'https://github.com/sakinakazmi/notes-devops-tests.git'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'rm -rf results && mkdir results'
                script {
                    // Who pushed? Read it from the commit itself.
                    env.PUSHER_NAME  = sh(script: 'git log -1 --format=%an', returnStdout: true).trim()
                    env.PUSHER_EMAIL = sh(script: 'git log -1 --format=%ae', returnStdout: true).trim()
                    env.COMMIT_TITLE = sh(script: 'git log -1 --format=%s', returnStdout: true).trim()
                }
            }
        }

        stage('Deploy') {
            steps {
                sh 'docker compose -p $PROJECT -f $CI_COMPOSE up -d --force-recreate'
            }
        }

        stage('Verify') {
            steps {
                sh '''
                    for i in $(seq 1 36); do
                        if curl -sf http://localhost:8082/health; then
                            echo
                            exit 0
                        fi
                        sleep 5
                    done
                    docker compose -p $PROJECT -f $CI_COMPOSE logs --tail=50
                    exit 1
                '''
            }
        }

        stage('Test') {
            steps {
                dir('tests-repo') {
                    git branch: 'main', url: env.TEST_REPO, poll: false, changelog: false
                }
                sh '''
                    docker build -t notes-tests tests-repo
                    docker run --rm --shm-size=1g \
                        --network ${PROJECT}_default \
                        -u "$(id -u):$(id -g)" \
                        -e BASE_URL=http://web-ci:5000 \
                        -v "$WORKSPACE/results:/results" \
                        notes-tests
                '''
            }
            post {
                always {
                    junit testResults: 'results/results.xml', allowEmptyResults: true
                }
            }
        }
    }

    post {
        always {
            script {
                def email = env.PUSHER_EMAIL ?: ''
                if (!email.contains('@') || email.endsWith('noreply.github.com')) {
                    echo "No usable email address in the commit ('${email}'), so no email was sent."
                } else {
                    def results = fileExists('results/summary.txt')
                        ? readFile('results/summary.txt')
                        : 'The tests did not run. Please see the attached build log.'
                    emailext(
                        to: email,
                        subject: "[${currentBuild.currentResult}] ${env.JOB_NAME} build #${env.BUILD_NUMBER} - Selenium test results",
                        mimeType: 'text/plain',
                        attachLog: true,
                        body: """Hello ${env.PUSHER_NAME},

Your push was deployed and tested.

Commit : ${env.COMMIT_TITLE}
Result : ${currentBuild.currentResult}
Build  : ${env.BUILD_URL}

${results}
"""
                    )
                }
            }
        }
    }
}
