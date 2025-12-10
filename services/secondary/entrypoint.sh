set -e

export NODE_ROLE=secondary
export USER_SERVICE_PORT=8080

export PEER_HOST=primary
export PEER_PORT=8080

echo "[secondary] starting user service on :${USER_SERVICE_PORT}"
python3 -m user_service &

echo "[secondary] starting BIND9 (slave) with /etc/bind/named.conf"
exec named -g -c /etc/bind/named.conf
