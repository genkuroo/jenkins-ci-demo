// The pipeline for this repo, run by the self-hosted Jenkins on the Pi 500.
// Jenkins checks main for new commits every 2 minutes (Poll SCM, set up by
// pi-ansible's jenkins role), then:
//
//   Test    run the test suite in a throwaway virtualenv
//   Deploy  ask the Pi 400 to build and run THIS commit, over an SSH key that
//           can run one script there and nothing else
//   Verify  check the public page now reports this commit
//
// The Docker image is built on the Pi 400, not here: the Pi 500 has no Docker,
// and giving Jenkins Docker access would be root-equivalent on this machine.

pipeline {
  agent any

  options {
    disableConcurrentBuilds()                       // one deploy at a time
    timeout(time: 15, unit: 'MINUTES')              // a hung step can't hold the queue forever
    buildDiscarder(logRotator(numToKeepStr: '50'))  // keep disk use bounded
  }

  environment {
    DEPLOY_HOST = 'homelab'                          // the Pi 400, over Tailscale
    BUILD_JSON  = 'https://ci.gen-kuro.com/build.json'
  }

  stages {
    stage('Test') {
      steps {
        sh '''
          python3 -m venv .venv
          .venv/bin/pip install --quiet --disable-pip-version-check -r requirements-dev.txt
          .venv/bin/pytest --junitxml=test-results.xml
        '''
      }
      post {
        // Runs even when tests fail, so the failures show on the Test Result page.
        // allowEmptyResults: if setup failed before pytest ran, there's no report,
        // and the setup error should be the one you see, not "no report found".
        always { junit testResults: 'test-results.xml', allowEmptyResults: true }
      }
    }

    stage('Deploy') {
      steps {
        // The key comes from Jenkins's credential store (loaded by JCasC) and
        // exists as a temp file only for this block. Single quotes on purpose:
        // the shell expands the variables, so the secret never passes through
        // Groovy string interpolation (which Jenkins warns can leak it).
        withCredentials([sshUserPrivateKey(credentialsId: 'ci-demo-deploy',
                                           keyFileVariable: 'DEPLOY_KEY',
                                           usernameVariable: 'DEPLOY_USER')]) {
          // The Pi 400 ignores this as a command and runs deploy-ci-demo.sh,
          // which gets "<commit> <build>" as data and validates it.
          sh 'ssh -i "$DEPLOY_KEY" -o BatchMode=yes -o IdentitiesOnly=yes "$DEPLOY_USER@$DEPLOY_HOST" "$GIT_COMMIT $BUILD_NUMBER"'
        }
      }
    }

    stage('Verify') {
      steps {
        // "The deploy command finished" isn't proof. Proof is the public page
        // reporting the exact commit this build tested. Up to 2 minutes.
        sh '''
          for attempt in $(seq 1 24); do
            live=$(curl -fsS --max-time 5 "$BUILD_JSON" 2>/dev/null \
                   | python3 -c 'import sys, json; print(json.load(sys.stdin)["commit"])' 2>/dev/null || true)
            if [ "$live" = "$GIT_COMMIT" ]; then
              echo "Live at $BUILD_JSON: commit $GIT_COMMIT, build #$BUILD_NUMBER"
              exit 0
            fi
            sleep 5
          done
          echo "Expected commit $GIT_COMMIT, but the page shows: ${live:-nothing}"
          exit 1
        '''
      }
    }
  }
}
