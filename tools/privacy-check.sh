#!/bin/sh
# Refuse to commit if changes to tracked files (staged or not, so `git commit -a`
# is covered too) contain any of your private values.
#
# The values live outside the repo, one fixed string per line:
#   ~/.config/armv6-image-study/private-patterns.txt   (chmod 600)
# so the check is public but the values are not.
#
# Usage: tools/privacy-check.sh && git commit ...
set -eu
pat="${PRIVATE_PATTERNS:-$HOME/.config/armv6-image-study/private-patterns.txt}"
if [ ! -s "$pat" ]; then
    echo "privacy-check: no pattern file at $pat; refusing to pass" >&2
    exit 2
fi
# Added lines only, in every changed tracked file against HEAD (text and data alike).
if git diff HEAD -U0 --no-color | grep '^+' | grep -v '^+++' | grep -i -F -f "$pat" >/dev/null; then
    echo "privacy-check: changes contain a private value. Matching files:" >&2
    for f in $(git diff HEAD --name-only); do
        cat "$f" 2>/dev/null | grep -q -i -F -f "$pat" && echo "  $f" >&2
    done
    exit 1
fi
# Compressed files show only as "Binary files differ" above: read them decompressed.
for f in $(git diff HEAD --name-only --diff-filter=AM); do
    case "$f" in
        *.gz)
            if gzip -dc < "$f" 2>/dev/null | grep -q -i -F -f "$pat"; then
                echo "privacy-check: compressed file contains a private value: $f" >&2
                exit 1
            fi ;;
    esac
done
# Commit metadata: author and committer email.
for e in "$(git config user.email)"; do
    if printf '%s\n' "$e" | grep -q -i -F -f "$pat"; then
        echo "privacy-check: git user.email is a private value" >&2
        exit 1
    fi
done
echo "privacy-check: ok"
