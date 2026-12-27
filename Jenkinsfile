// Every push: rebuild the web server image -> push it to Docker Hub -> roll it out on the K3s cluster.
// Jenkins runs on the master machine, so it uses the kubeconfig file of K3s.
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout()
        timeout(time: 9, unit: 'MINUTES')
    }

    triggers {
        githubPush()
    }

    environment {
        IMAGE      = 'sakinaabbas/notes-app'
        KUBECONFIG = '/etc/rancher/k3s/k3s.yaml'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.TAG = "k3s-${env.BUILD_NUMBER}-" + sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                }
                sh 'echo "RESPONSE_DELAY is $(cat RESPONSE_DELAY)"'
            }
        }

        stage('Build image') {
            steps {
                // k3s is the tag named in k8s/web-deployment.yaml, so it always points to the newest build
                sh 'docker build -t "$IMAGE:$TAG" -t "$IMAGE:k3s" .'
            }
        }

        stage('Push to Docker Hub') {
            steps {
                retry(3) {
                    sh 'docker push "$IMAGE:$TAG" && docker push "$IMAGE:k3s"'
                }
            }
        }

        stage('Roll out on K3s') {
            steps {
                sh '''
                    kubectl set image deployment/web-deployment web="$IMAGE:$TAG"
                    kubectl rollout status deployment/web-deployment --timeout=240s
                '''
            }
        }

        stage('Verify') {
            steps {
                sh '''
                    kubectl get pods -l app=web -o wide
                    curl -sf -o /dev/null --max-time 30 \
                        -w "Home page: HTTP %{http_code} in %{time_total} s\\n" http://localhost:30080/
                '''
            }
        }
    }
}
