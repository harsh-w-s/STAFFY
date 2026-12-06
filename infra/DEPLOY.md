# Deploying Staffy for free (Oracle Cloud + DuckDNS + Caddy)

The whole stack runs on one free Oracle Cloud server with Docker Compose. Caddy in front gives free, automatic HTTPS. Total cost: **$0**.

```
Internet ──https──▶ Caddy (80/443) ──▶ Nginx (frontend) ──▶ /api → Spring, /copilot → copilot
                                                             MySQL, Postgres: not reachable from outside
```

> Oracle's website changes from time to time, so button names may differ slightly.

## 1. Create the Oracle account
1. Sign up at [cloud.oracle.com](https://cloud.oracle.com) → **Start for free**.
2. Choose a **home region** close to you (for example India South (Hyderabad) or India West (Mumbai)). You can't change it later.
3. The card is only for identity checks. Stay on **Always Free** resources and nothing is charged.

## 2. Create the server
**Compute → Instances → Create instance**
- **Image:** Canonical Ubuntu 24.04
- **Shape:** Ampere → `VM.Standard.A1.Flex`, **2 OCPU, 12 GB RAM** (the free limit is 4 OCPU / 24 GB in total)
  - "Out of capacity"? Try another availability domain, or try again later.
- **Networking:** create a new VCN with a **public subnet**, and **assign a public IPv4 address**.
- **SSH keys:** "Generate a key pair for me" → **download the private key** (you need it to log in).
- Create it, then copy its **public IP address**.

## 3. Open ports 80 and 443
1. In Oracle: open the instance's **subnet → Security list → Add ingress rules**. Add two rules with source `0.0.0.0/0`, protocol TCP, destination ports `80` and `443`.
2. On the server (step 5), Ubuntu's own firewall also needs to allow them:
   ```bash
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
   sudo netfilter-persistent save
   ```

## 4. Get a free domain name
1. Sign in at [duckdns.org](https://www.duckdns.org) (with GitHub or Google).
2. Add a subdomain, e.g. `staffy-demo` → `staffy-demo.duckdns.org`.
3. Put the server's public IP in **current ip** and click **update ip**.

## 5. Log in to the server
From PowerShell on Windows (replace the key path and IP):
```powershell
icacls "C:\path\to\ssh-key.key" /inheritance:r /grant:r "$($env:USERNAME):R"
ssh -i "C:\path\to\ssh-key.key" ubuntu@YOUR_SERVER_IP
```

## 6. Install Docker and get the code
```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu
exit        # log out and back in so the docker group applies
```
```bash
git clone https://github.com/harsh-w-s/STAFFY.git
cd STAFFY/infra
sh new-env.sh staffy-demo.duckdns.org    # your domain: creates .env with new random secrets
nano .env                                # paste your Gemini key into LLM_API_KEY, save (Ctrl+O, Enter, Ctrl+X)
```

## 7. Start it
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```
- The first build takes about 5–10 minutes.
- Then open `https://staffy-demo.duckdns.org`. Caddy gets the certificate on the first visit, which can take a few seconds.
- Status and logs:
  ```bash
  docker compose ps
  docker compose logs -f caddy
  ```

## Updating after new commits
```bash
cd ~/STAFFY && git pull
cd infra && docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

## Cost and abuse protection
| Risk | Protection |
|---|---|
| LLM bill | Gemini free tier on a Google project **without billing**, so it can't charge. Check in [AI Studio](https://aistudio.google.com) that the key's plan says *Free*. |
| One visitor using up the free quota | Nginx: 6 chat messages a minute per IP (short bursts allowed), and a login limit |
| Many visitors on the shared demo accounts | Copilot: 100 messages per account per hour, and 500 per day for everyone (`CHAT_DAILY_LIMIT`) |
| Demo data getting messy | Everything resets at 03:00 UTC every night (`DEMO_RESET_CRON`) |
| Databases exposed | MySQL and Postgres aren't published; only ports 80 and 443 are open |

## Good to know
- Oracle may **reclaim Always Free servers that sit idle** (very low CPU, network and memory use over 7 days). A demo with visitors is usually fine; if it gets reclaimed, recreate it with these steps.
- If the server's IP changes, update it on DuckDNS.
- **Never reuse** the local `.env` secrets. `new-env.sh` generates new ones on the server.
