set -e

export NODE_ROLE=primary
export USER_SERVICE_PORT=8080

export PEER_HOST=secondary
export PEER_PORT=8080

echo "[primary] starting user service on :${USER_SERVICE_PORT}"
python3 -m user_service &

echo "[primary] starting BIND9 (master) with /etc/bind/named.conf"
exec named -g -c /etc/bind/named.conf
