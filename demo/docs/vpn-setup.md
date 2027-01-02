# Corporate VPN Setup Guide

Acme Corp uses WireGuard to provide encrypted access to internal engineering servers, staging dashboards, and finance tools while working remotely. All laptops managed by IT come with a compatible OS baseline, and every employee can set up the VPN in under ten minutes.

## Step 1: Install the WireGuard Client

Download and install the official WireGuard application for your operating system from the Acme IT Software Portal (`https://portal.acme.test/software`). macOS users should install WireGuard from the approved company App Store catalog, Windows users should run the signed MSI installer as a standard user, and Ubuntu users can install the `wireguard` package from the internal apt mirror.

## Step 2: Generate Your Device Profile

Sign in to the Acme VPN Self-Service portal at `https://vpn.acme.test` using your corporate SSO email and authenticator app. Choose **Add Device**, enter your laptop asset tag (for example `ACME-LT-0412`), and select the nearest gateway region (`Mumbai`, `Frankfurt`, or `Virginia`). Download the generated `.conf` tunnel configuration file. Keep this file private because it contains your device private key; delete it from your Downloads folder once imported.

## Step 3: Import and Connect

Open the WireGuard application, click **Import tunnel(s) from file**, and select the downloaded configuration file. Toggle the tunnel switch to **Active**. When prompted, approve the one-time multi-factor authentication push notification on your phone.

## Step 4: Verify Connectivity

Acme Corp uses split tunneling, so only internal corporate subnet traffic (`10.42.0.0/16`) routes through the VPN while regular internet browsing stays local. Confirm the connection works by visiting `https://intranet.acme.test` or verifying that the WireGuard status pane shows **Latest handshake** within the last two minutes and non-zero **Data received**.

## Troubleshooting

If the tunnel shows active but internal pages time out, disconnect and reconnect once to refresh your gateway lease, verify your system clock is synced automatically, and confirm your local home Wi-Fi does not also use `10.42.0.0/16`. If handshakes still fail after switching networks, open a high-priority IT ticket in DeskPilot with a screenshot of your WireGuard log.
