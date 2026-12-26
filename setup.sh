#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -e .env ]; then echo 'Keeping existing .env'; exit 0; fi
umask 077
set -C
{
  for key in POSTGRES_PASSWORD READER_KEY WRITER_KEY; do
    printf '%s=%s\n' "$key" "$(openssl rand -hex 32)"
  done
} > .env
echo "Generated local keys in .env. Keep that file private."
