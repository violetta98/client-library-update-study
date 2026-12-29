#!/bin/bash
# java_quiet.sh PROJECT V1 V2: two more copies with the limits (volume build-PROJECT, sides q1 and q2) for the update without a known change.
# Install step with network. Packages go to the volume build-m2; the packages of the study are only read.
p=$1; out=~/build/out
docker run --rm --name build-$p-quiet-install --memory 8g --cpus 2 --pids-limit 3000 -v build-$p:/work -v pairs-m2:/root/.m2:ro -v build-m2:/m2 -v ~/study/languages/java/settings.xml:/settings.xml:ro \
  client-update-projects bash -c '
  p=$1; export JAVA_HOME=/opt/java17
  M="mvn -B -q -s /settings.xml -Dmaven.repo.local=/m2 -Dmaven.repo.local.tail=/root/.m2/repository -Dmaven.repo.local.tail.ignoreAvailability=true -Dcheckstyle.skip -Denforcer.skip -Drat.skip -Dspotbugs.skip -Dpmd.skip -Djacoco.skip -Dlicense.skip -Dspotless.check.skip -Dimpsort.skip -Dformatter.skip -Dfrontend.skip"
  for pair in q1:$2 q2:$3; do side=${pair%%:*}; version=${pair#*:}
    rm -rf /work/$side; cp -a /work/old /work/$side; cd /work/$side || exit 1; more=
    case $p in
    data-prepper) export JAVA_HOME=/opt/java11 GRADLE_USER_HOME=/work/gradle; sed "s/dynamodb:[0-9.]*/dynamodb:$version/" /work/cp-old.gradle > /work/cp-$side.gradle
      sh ./gradlew --no-daemon --console=plain -q -I /work/cp-$side.gradle :data-prepper-plugins:dynamodb-source-coordination-store:ownCp ;;
    ontop) sed -i "/<artifactId>snowflake-jdbc</,/<\/dependency>/s|<version>.*</version>|<version>$version</version>|" test/lightweight-tests/pom.xml
      $M -pl test/lightweight-tests -am test-compile dependency:build-classpath -Dmdep.outputFile=/work/cp-$side ;;
    evomaster) sed -i "s|<io.lettuce.core.version>.*<|<io.lettuce.core.version>$version<|" pom.xml; more=client-java/controller/target/classes:
      $M -pl client-java/controller -am test-compile dependency:build-classpath -Dmdep.outputFile=/work/cp-$side ;;
    keycloak-config-cli) sed -i "s|<keycloak.version>[0-9.]*<|<keycloak.version>$version<|" pom.xml; more=target/classes:
      $M test-compile dependency:build-classpath -Dmdep.outputFile=/work/cp-$side ;;
    esac
    [ $more ] && echo "/work/$side/$more$(cat /work/cp-$side)" > /work/cp-$side
    echo $side $version; tr : "\n" < /work/cp-$side | grep -E "lettuce-core|awssdk/(dynamodb|sdk-core)|software.amazon.awssdk/|snowflake-jdbc|keycloak-admin"
  done' _ $p $2 $3 > $out/$p.quiet_install.log 2>&1
echo "exit $?" >> $out/$p.quiet_install.log
