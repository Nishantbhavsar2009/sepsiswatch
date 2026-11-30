#!/bin/sh
# Downloads PhysioNet/CinC 2019 training sets A and B (open data, ~40k small .psv files) from the public PhysioNet S3 mirror.
set -e
cd "$(dirname "$0")/.."
B=https://physionet-open.s3.amazonaws.com/challenge-2019/1.0.0
mkdir -p data/raw/setA data/raw/setB
for s in A B; do
  curl -s "https://physionet.org/files/challenge-2019/1.0.0/training/training_set$s/" | grep -o 'p[0-9]*\.psv' | sort -u > data/raw/list$s.txt
  sed "s#^\(.*\)#url = \"$B/training/training_set$s/\1\"\noutput = \"data/raw/set$s/\1\"#" data/raw/list$s.txt > data/raw/cfg$s.txt
  curl -s --parallel --parallel-max 60 --retry 3 -K data/raw/cfg$s.txt
done
curl -s "$B/LICENSE.txt" -o data/raw/LICENSE.txt
echo "A: $(ls data/raw/setA | wc -l) files, B: $(ls data/raw/setB | wc -l) files (expect 20336 and 20000)"
