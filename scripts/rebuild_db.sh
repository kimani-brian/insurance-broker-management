#!/bin/bash
# Rebuild the `insurance` database on a Kenyan (KE) company + l10n_ke chart with the broker modules.
# Keeps the existing admin login/password hash. A pg_dump backup is written first.
# usage: scripts/rebuild_db.sh [--seed]      (run from the insurance project directory)
set -euo pipefail
DB=${DB:-insurance}
COMPANY=${COMPANY:-Insurance Broker Demo Ltd}
PG=insurance_postgres_database
OD=insurance_odoo_platform
STAMP=$(date +%Y%m%d_%H%M%S)
mkdir -p backups
echo ">> backup -> backups/${DB}_${STAMP}.sql.gz"
docker exec $PG pg_dump -U odoo "$DB" | gzip > "backups/${DB}_${STAMP}.sql.gz"
ADMIN_LOGIN=$(docker exec $PG psql -U odoo -d $DB -Atc "select login from res_users where id=2")
ADMIN_PW=$(docker exec $PG psql -U odoo -d $DB -Atc "select password from res_users where id=2")
echo ">> dropping and re-creating $DB"
docker exec $PG psql -U odoo -d postgres -c "select pg_terminate_backend(pid) from pg_stat_activity where datname='$DB'" >/dev/null
docker exec $PG psql -U odoo -d postgres -c "drop database if exists $DB"
ODOO="odoo --http-port=8099 --gevent-port=8098 --log-level=warn --stop-after-init"
docker exec $OD bash -c "$ODOO -d $DB -i base --without-demo=True" 2>&1 | grep -E "ERROR|CRITICAL" || true
docker exec -i -e COMPANY="$COMPANY" $OD odoo shell -d $DB --no-http --log-level=error <<'PY'
import os
ke = env.ref('base.ke'); kes = env.ref('base.KES'); kes.active = True
env.company.write({'name': os.environ.get('COMPANY', 'Insurance Broker Demo Ltd'), 'country_id': ke.id, 'currency_id': kes.id, 'city': 'Nairobi'})
env.cr.commit()
PY
docker exec $OD bash -c "$ODOO -d $DB -i insurance_broker_management,insurance_broker_suite" 2>&1 | grep -E "ERROR|CRITICAL" || true
docker exec $PG psql -U odoo -d $DB -c "update res_users set login='$ADMIN_LOGIN', password='$ADMIN_PW' where id=2" >/dev/null
if [ "${1:-}" = "--seed" ]; then
  docker exec -i $OD odoo shell -d $DB --no-http --log-level=warn < scripts/seed_demo.py
fi
echo ">> done. Restart the web server to pick up the new code:  docker restart $OD"
