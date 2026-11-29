cd /src
for v in "" v1 2 v2; do
  env GOOS=linux GOARCH=amd64 GOAMD64="$v" CGO_ENABLED=0 go build -o /tmp/p . || continue
  d=$(go tool objdump -s 'main.count' /tmp/p)
  printf 'GOAMD64=%-4s runtime CPU check: %s  POPCNT: %s\n' "'$v'" "$(echo "$d" | grep -c x86HasPOPCNT)" "$(echo "$d" | grep -c -i POPCNT)"
done
