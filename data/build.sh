#!/bin/bash
set -euo pipefail

gcc -O2 -Wall -Wextra -std=c99 -o candidate src/uniq.c src/main.c
