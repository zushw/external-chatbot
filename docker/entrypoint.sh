#!/bin/sh
set -e

# wait for Postgres
wait_for_db() {
  if [ -z "${DB_HOST}" ]; then
    echo "DB_HOST not set; skipping wait."
    return
  fi
  echo "Waiting for Postgres at ${DB_HOST}:${DB_PORT:-5432}..."
  until pg_isready -h "${DB_HOST}" -p "${DB_PORT:-5432}" -q; do
    sleep 1
  done
  echo "Postgres is ready."
}

python src/manage.py bootstrap_app --quiet

case "$1" in
  web)
    wait_for_db
    python src/manage.py migrate --noinput
    if [ "${DJANGO_COLLECTSTATIC:-0}" = "1" ]; then
      python src/manage.py collectstatic --noinput
    fi
    exec gunicorn config.wsgi:application --bind 0.0.0.0:8080 --workers ${GUNICORN_WORKERS:-3} --timeout ${GUNICORN_TIMEOUT:-60}
    ;;
  worker)
    wait_for_db
    exec celery -A config.celery:app worker -l info -Q maintenance,celery
    ;;
  beat)
    wait_for_db
    exec celery -A config.celery:app beat -l info
    ;;
  *)
    exec "$@"
    ;;
esac
