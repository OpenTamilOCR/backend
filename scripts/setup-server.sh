#!/usr/bin/env bash
# =============================================================================
# TamilOCR Backend - First Server Setup Script (Ubuntu 24.04 LTS)
# =============================================================================
# Run this ONCE on a fresh DigitalOcean Ubuntu 24.04 LTS droplet.
# This script idempotently prepares the server for TamilOCR deployment.
#
# Usage:
#   scp scripts/setup-server.sh root@<server-ip>:~
#   ssh root@<server-ip>
#   chmod +x setup-server.sh
#   ./setup-server.sh
#
# What it does:
#   1. Updates system packages
#   2. Configures firewall (UFW)
#   3. Creates tamilocr user
#   4. Installs Docker and Docker Compose
#   5. Configures swap
#   6. Sets up automatic security updates
#   7. Installs Fail2Ban
#   8. Hardens SSH configuration
#   9. Creates filesystem layout
# =============================================================================
set -euo pipefail

echo "=== TamilOCR Server Setup ==="
echo "This script prepares an Ubuntu 24.04 LTS server for TamilOCR deployment."

# --- Check prerequisites ---
if [[ "$(id -u)" -ne 0 ]]; then
    echo "ERROR: This script must be run as root."
    exit 1
fi

OS_VERSION="$(lsb_release -rs 2>/dev/null || echo 'unknown')"
if [[ "${OS_VERSION}" != "24.04" ]]; then
    echo "WARNING: This script is designed for Ubuntu 24.04 LTS (detected: ${OS_VERSION})."
    echo "         Some commands may need adjustment."
fi

# =============================================================================
# 1. System Updates
# =============================================================================
echo ""
echo "=== 1. Updating system packages ==="
apt-get update
apt-get upgrade -y
apt-get autoremove -y

# =============================================================================
# 2. Required System Packages
# =============================================================================
echo ""
echo "=== 2. Installing required system packages ==="
apt-get install -y --no-install-recommends \
    curl \
    wget \
    git \
    ufw \
    fail2ban \
    unattended-upgrades \
    apt-listchanges \
    ca-certificates \
    gnupg \
    lsb-release \
    htop \
    iotop \
    net-tools \
    dnsutils \
    postgresql-client \
    python3 \
    python3-pip \
    python3-venv \
    jq \
    tree \
    logrotate

# =============================================================================
# 3. Configure Unattended Upgrades (Automatic Security Updates)
# =============================================================================
echo ""
echo "=== 3. Configuring automatic security updates ==="
cat > /etc/apt/apt.conf.d/50unattended-upgrades << 'EOF'
Unattended-Upgrade::Allowed-Origins {
    "${distro_id}:${distro_codename}-security";
    "${distro_id}:${distro_codename}-updates";
};
Unattended-Upgrade::AutoFixInterruptedDpkg "true";
Unattended-Upgrade::MinimalSteps "true";
Unattended-Upgrade::Remove-Unused-Kernel-Packages "true";
Unattended-Upgrade::Remove-Unused-Dependencies "true";
Unattended-Upgrade::Automatic-Reboot "false";
Unattended-Upgrade::Automatic-Reboot-Time "03:00";
EOF

cat > /etc/apt/apt.conf.d/20auto-upgrades << 'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Download-Upgradeable-Packages "1";
APT::Periodic::AutocleanInterval "7";
APT::Periodic::Unattended-Upgrade "1";
EOF

systemctl restart unattended-upgrades || true

# =============================================================================
# 4. Swap Configuration
# =============================================================================
echo ""
echo "=== 4. Configuring swap ==="
if [[ "$(swapon --show 2>/dev/null | wc -l)" -lt 2 ]]; then
    SWAP_SIZE_MB=2048
    echo "Creating ${SWAP_SIZE_MB}MB swap file..."
    fallocate -l "${SWAP_SIZE_MB}M" /swapfile || dd if=/dev/zero of=/swapfile bs=1M count="${SWAP_SIZE_MB}"
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    if ! grep -q "/swapfile" /etc/fstab; then
        echo "/swapfile none swap sw 0 0" >> /etc/fstab
    fi
    # Set swappiness for server workloads
    sysctl vm.swappiness=10
    echo "vm.swappiness=10" > /etc/sysctl.d/99-swap.conf
    echo "Swap configured: ${SWAP_SIZE_MB}MB"
else
    echo "Swap already configured:"
    swapon --show
fi

# =============================================================================
# 5. Firewall (UFW)
# =============================================================================
echo ""
echo "=== 5. Configuring UFW firewall ==="
ufw --force reset
ufw default deny incoming
ufw default allow outgoing

# SSH (restrict to your IP if possible)
ufw allow ssh

# HTTP/HTTPS for Caddy reverse proxy
ufw allow 80/tcp
ufw allow 443/tcp

# Caddy admin API (internal only)
ufw allow from 127.0.0.1 to any port 2019 proto tcp

# Deny all other ports
ufw --force enable
ufw status verbose

# =============================================================================
# 6. SSH Hardening
# =============================================================================
echo ""
echo "=== 6. Hardening SSH configuration ==="
SSHD_CONFIG="/etc/ssh/sshd_config"

# Backup original
cp "${SSHD_CONFIG}" "${SSHD_CONFIG}.bak"

# Apply hardening settings
sed -i 's/^#PermitRootLogin.*/PermitRootLogin prohibit-password/' "${SSHD_CONFIG}"
sed -i 's/^PermitRootLogin.*/PermitRootLogin prohibit-password/' "${SSHD_CONFIG}"
sed -i 's/^#PasswordAuthentication.*/PasswordAuthentication no/' "${SSHD_CONFIG}"
sed -i 's/^PasswordAuthentication.*/PasswordAuthentication no/' "${SSHD_CONFIG}"
sed -i 's/^#PubkeyAuthentication.*/PubkeyAuthentication yes/' "${SSHD_CONFIG}"
sed -i 's/^PubkeyAuthentication.*/PubkeyAuthentication yes/' "${SSHD_CONFIG}"
sed -i 's/^#MaxAuthTries.*/MaxAuthTries 3/' "${SSHD_CONFIG}"
sed -i 's/^MaxAuthTries.*/MaxAuthTries 3/' "${SSHD_CONFIG}"
sed -i 's/^#ClientAliveInterval.*/ClientAliveInterval 300/' "${SSHD_CONFIG}"
sed -i 's/^ClientAliveInterval.*/ClientAliveInterval 300/' "${SSHD_CONFIG}"
sed -i 's/^#ClientAliveCountMax.*/ClientAliveCountMax 2/' "${SSHD_CONFIG}"
sed -i 's/^ClientAliveCountMax.*/ClientAliveCountMax 2/' "${SSHD_CONFIG}"

# Ensure these settings are present
grep -q "^Protocol 2" "${SSHD_CONFIG}" || echo "Protocol 2" >> "${SSHD_CONFIG}"
grep -q "^X11Forwarding no" "${SSHD_CONFIG}" || echo "X11Forwarding no" >> "${SSHD_CONFIG}"
grep -q "^AllowTcpForwarding no" "${SSHD_CONFIG}" || echo "AllowTcpForwarding no" >> "${SSHD_CONFIG}"

systemctl restart sshd
echo "SSH hardened. Ensure your SSH key is added before disconnecting!"

# =============================================================================
# 7. Fail2Ban Configuration
# =============================================================================
echo ""
echo "=== 7. Configuring Fail2Ban ==="
cat > /etc/fail2ban/jail.local << 'EOF'
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime = 86400

[caddy]
enabled = true
port = http,https
filter = caddy
logpath = /var/log/caddy/*.log
maxretry = 10
bantime = 3600
EOF

systemctl enable fail2ban
systemctl restart fail2ban || true
fail2ban-client status || true

# =============================================================================
# 8. Docker Installation
# =============================================================================
echo ""
echo "=== 8. Installing Docker ==="
if ! command -v docker &>/dev/null; then
    curl -fsSL https://get.docker.com | bash
    systemctl enable docker
    systemctl start docker
    echo "Docker installed: $(docker --version)"
else
    echo "Docker already installed: $(docker --version)"
fi

# Install Docker Compose plugin
if ! docker compose version &>/dev/null; then
    echo "Installing Docker Compose plugin..."
    apt-get install -y docker-compose-plugin || {
        DOCKER_CONFIG="${DOCKER_CONFIG:-$HOME/.docker}"
        mkdir -p "${DOCKER_CONFIG}/cli-plugins"
        curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o "${DOCKER_CONFIG}/cli-plugins/docker-compose"
        chmod +x "${DOCKER_CONFIG}/cli-plugins/docker-compose"
    }
fi
echo "Docker Compose: $(docker compose version)"

# =============================================================================
# 9. Create tamilocr user
# =============================================================================
echo ""
echo "=== 9. Creating tamilocr user ==="
if id "tamilocr" &>/dev/null; then
    echo "User tamilocr already exists."
else
    useradd -m -s /bin/bash -G docker tamilocr
    echo "User tamilocr created and added to docker group."
fi

# =============================================================================
# 10. Filesystem Layout
# =============================================================================
echo ""
echo "=== 10. Creating filesystem layout ==="
mkdir -p /opt/tamilocr
mkdir -p /opt/tamilocr/data/storage
mkdir -p /opt/tamilocr/data/redis
mkdir -p /opt/tamilocr/data/backups
mkdir -p /opt/tamilocr/logs
mkdir -p /opt/tamilocr/caddy

chown -R tamilocr:tamilocr /opt/tamilocr
echo "Filesystem layout created at /opt/tamilocr/"

# =============================================================================
# 11. Log Rotation (Docker containers)
# =============================================================================
echo ""
echo "=== 11. Configuring Docker log rotation ==="
mkdir -p /etc/docker
cat > /etc/docker/daemon.json << 'EOF'
{
    "log-driver": "local",
    "log-opts": {
        "max-size": "10m",
        "max-file": "3",
        "compress": "true"
    },
    "storage-driver": "overlay2",
    "live-restore": true
}
EOF
systemctl restart docker || true

# =============================================================================
# 12. Kernel Parameters for Production
# =============================================================================
echo ""
echo "=== 12. Setting kernel parameters ==="
cat > /etc/sysctl.d/99-production.conf << 'EOF'
# TCP tuning
net.core.somaxconn = 65535
net.ipv4.tcp_max_syn_backlog = 65535
net.ipv4.tcp_fin_timeout = 15
net.ipv4.tcp_tw_reuse = 1
net.ipv4.tcp_slow_start_after_idle = 0

# File limits
fs.file-max = 2097152

# Virtual memory
vm.swappiness = 10
vm.dirty_ratio = 30
vm.dirty_background_ratio = 5

# Network
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.all.accept_source_route = 0
net.ipv4.conf.all.rp_filter = 1
EOF
sysctl --system || true

# =============================================================================
# Summary
# =============================================================================
echo ""
echo "========================================="
echo " Server setup complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "  1. Copy your project files to /opt/tamilocr/"
echo "     rsync -avz --exclude='.git' --exclude='__pycache__' ./ tamilocr@<server>:/opt/tamilocr/"
echo ""
echo "  2. Create .env file with production values:"
echo "     cp deploy/env/.env.production.example /opt/tamilocr/.env"
echo "     nano /opt/tamilocr/.env"
echo ""
echo "  3. Deploy the application:"
echo "     cd /opt/tamilocr && ./scripts/deploy.sh"
echo ""
echo "  4. Verify the deployment:"
echo "     ./scripts/verify.sh"
echo ""
echo "  5. Point your domain's DNS A record to this server's IP."
echo "     Then configure Caddy with your domain in deploy/caddy/Caddyfile.production"
echo ""
echo "Important:"
echo "  - TEST SSH LOGIN IN A NEW TERMINAL before closing this session!"
echo "  - Default root password login is now disabled."
echo "  - Only SSH key authentication is permitted."
echo "  - Firewall is active: only SSH, HTTP, and HTTPS are open."
echo "  - Fail2Ban is monitoring SSH and Caddy."
echo "  - Automatic security updates are enabled."
echo "  - Docker is installed with live-restore enabled."
echo ""  