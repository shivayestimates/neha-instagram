#!/usr/bin/env bash
# Opens a message (GitHub issue) once. Usage: message.sh "title" body-file
set -e
COUNT=$(T="$1" gh issue list --state all --limit 100 --json title --jq 'map(select(.title == env.T)) | length')
[ "$COUNT" = "0" ] || exit 0
{ echo "@$GITHUB_REPOSITORY_OWNER"; echo; cat "$2"; } > /tmp/message.md
gh issue create --title "$1" --body-file /tmp/message.md
