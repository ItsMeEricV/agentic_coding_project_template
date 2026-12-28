#!/usr/bin/env bash
# Create a worktree with its own web port: ./cli/worktree-add.sh <name>
set -euo pipefail

name=$1
count=$(git worktree list | wc -l)
port=$((3000 + count))

git worktree add "../$name" -b "$name"
echo "WEB_PORT=$port" > "../$name/.env.docker"
echo "Created ../$name on port $port"
