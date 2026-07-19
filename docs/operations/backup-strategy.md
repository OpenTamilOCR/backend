# Backup Strategy

## PostgreSQL

| Component | Method | Frequency | Retention |
|-----------|--------|-----------|-----------|
| Full database | `pg_dump` | Daily | 30 days |
| WAL archiving | Continuous archiving | Continuous | 7 days |
| Schema-only | `pg_dump --schema-only` | Per migration | Indefinite |

### Daily Backup Command

```bash
pg_dump \
  --format=custom \
  --compress=9 \
  --file=/backups/postgres/tamilocr_$(date +%Y%m%d_%H%M%S).dump \
  --username=tamilocr \
  --dbname=tamilocr
```

### WAL Archiving

Configure `archive_mode=on` and `archive_command` in `postgresql.conf`:

```conf
archive_mode = on
archive_command = 'cp %p /backups/postgres/wal/%f'
archive_timeout = 60
```

### Retention

- Full dumps: 30 days (automated cleanup)
- WAL files: 7 days
- Monthly snapshots: 12 months

## Redis

| Component | Method | Frequency |
|-----------|--------|-----------|
| RDB snapshot | Auto (save intervals) | Every 5 min if 100+ keys changed |
| AOF (optional) | Append-only file | Every 1 second |

Redis persistence is configured via `redis.conf` or Docker volumes.

### Backup Command

```bash
redis-cli SAVE
cp /data/dump.rdb /backups/redis/dump_$(date +%Y%m%d).rdb
```

## Uploaded Files (Local Storage)

```bash
rsync -avz /app/data/storage/ /backups/storage/ --link-dest=/backups/storage/previous
```

## Object Storage (S3/R2)

Enable versioning on the bucket. Objects are immutable once written. No separate backup needed.

## Configuration

All configuration is stored in:

- `.env` — environment variables (backup separately)
- `docker-compose.yml` — in version control
- `pyproject.toml` — in version control
- `alembic.ini` — in version control

## Secrets

Secrets are NOT stored in the repository.

Backup secrets file:

```bash
cp .env /backups/secrets/.env.$(date +%Y%m%d)
gpg --symmetric --cipher-algo AES256 /backups/secrets/.env.$(date +%Y%m%d)
shred -u /backups/secrets/.env.$(date +%Y%m%d)
```

## Restore Procedures

### PostgreSQL

```bash
# Create target database
createdb -U tamilocr tamilocr_restore

# Restore from custom format dump
pg_restore \
  --format=custom \
  --clean \
  --no-owner \
  --dbname=tamilocr_restore \
  /backups/postgres/tamilocr_20250101_000000.dump

# Verify
psql -U tamilocr -d tamilocr_restore -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'"
```

### Redis

```bash
# Stop Redis
redis-cli SHUTDOWN

# Copy backup
cp /backups/redis/dump_20250101.rdb /data/dump.rdb

# Start Redis
redis-server
```

### Files

```bash
rsync -avz /backups/storage/ /app/data/storage/
```
