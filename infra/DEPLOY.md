# Deploying Staffy for free

| Option | Card needed | Notes |
|---|---|---|
| **A. Hugging Face Spaces** (current) | No | One container with everything inside. Sleeps after 48 h without visitors; the first visit after that takes 1–2 minutes. |
| B. Oracle Cloud Always Free VM | Yes (identity check) | Always on, your own server, Docker Compose + Caddy. |

## A. Hugging Face Spaces (no card)

```
Visitor ──https──▶ Hugging Face proxy ──▶ one container (port 7860):
                     Nginx ──▶ /api → Spring (+ MySQL), /copilot → copilot (+ Postgres)
```
The Space builds [`hf/Dockerfile`](hf/Dockerfile), which **clones this GitHub repo** and builds everything. The Space itself only holds two files.

### 1. Create the Space
1. Create a free account at [huggingface.co/join](https://huggingface.co/join) and confirm your email.
2. Go to [huggingface.co/new-space](https://huggingface.co/new-space):
   - **Space name:** `staffy`
   - **SDK:** Docker → **Blank**
   - **Hardware:** CPU basic (free)
   - **Visibility:** Public
3. Click **Create Space**.

### 2. Add the Gemini key
**Settings → Variables and secrets → New secret**
- Name `LLM_API_KEY`, value: your Gemini key.

That's the only setting needed. Optional extras:
- `JWT_SECRET` (secret): keeps visitors logged in across restarts.
- `CHAT_DAILY_LIMIT`, `CHAT_RATE_LIMIT_PER_HOUR` (variables): change the limits.

### 3. Upload the two files
**Files → Add file → Upload files**, upload these two files from this repo, then **Commit**:
- [`infra/hf/Dockerfile`](hf/Dockerfile)
- [`infra/hf/README.md`](hf/README.md) (replaces the Space's README; it tells Hugging Face to use port 7860)

The build starts on its own (about 10 minutes the first time). Watch it in the **Logs** tab.

### 4. Open it
`https://<your-username>-staffy.hf.space`

Share this direct link. The page on huggingface.co shows the app inside a frame, and some browsers block logins there.

### Updating after new commits
Push to GitHub, then in the Space: **Settings → Factory rebuild**. The Dockerfile re-clones the latest `main`.

### Good to know
- **Data resets** whenever the Space restarts or rebuilds. Demo mode seeds it again automatically.
- **Database passwords** are generated randomly at every start; the databases are only reachable inside the container.
- **Limits:** the same three layers as option B (per IP, per account, per day), so the free Gemini quota is protected.

---

## B. Oracle Cloud Always Free VM (needs a card)

The whole stack runs on one free Oracle Cloud server with Docker Compose. Caddy in front gives free, automatic HTTPS.

```
Internet ──https──▶ Caddy (80/443) ──▶ Nginx (frontend) ──▶ /api → Spring, /copilot → copilot
                                                             MySQL, Postgres: not reachable from outside
```

> Oracle's website changes from time to time, so button names may differ slightly.

### 1. Create the Oracle account
1. Sign up at [cloud.oracle.com](https://cloud.oracle.com) → **Start for free**.
2. Choose a **home region** close to you (for example India South (Hyderabad) or India West (Mumbai)). You can't change it later.
3. The card is only for identity checks. Stay on **Always Free** resources and nothing is charged.

### 2. Create the server
**Compute → Instances → Create instance**
- **Image:** Canonical Ubuntu 24.04
- **Shape:** Ampere → `VM.Standard.A1.Flex`, **2 OCPU, 12 GB RAM** (the free limit is 4 OCPU / 24 GB in total)
  - "Out of capacity"? Try another availability domain, or try again later.
- **Networking:** create a new VCN with a **public subnet**, and **assign a public IPv4 address**.
- **SSH keys:** "Generate a key pair for me" → **download the private key** (you need it to log in).
- Create it, then copy its **public IP address**.

### 3. Open ports 80 and 443
1. In Oracle: open the instance's **subnet → Security list → Add ingress rules**. Add two rules with source `0.0.0.0/0`, protocol TCP, destination ports `80` and `443`.
2. On the server (step 5), Ubuntu's own firewall also needs to allow them:
   ```bash
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
   sudo netfilter-persistent save
   ```

### 4. Get a free domain name
1. Sign in at [duckdns.org](https://www.duckdns.org) (with GitHub or Google).
2. Add a subdomain, e.g. `staffy-demo` → `staffy-demo.duckdns.org`.
3. Put the server's public IP in **current ip** and click **update ip**.

### 5. Log in to the server
From PowerShell on Windows (replace the key path and IP):
```powershell
icacls "C:\path\to\ssh-key.key" /inheritance:r /grant:r "$($env:USERNAME):R"
ssh -i "C:\path\to\ssh-key.key" ubuntu@YOUR_SERVER_IP
```

### 6. Install Docker and get the code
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

### 7. Start it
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

### Updating after new commits
```bash
cd ~/STAFFY && git pull
cd infra && docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

### Cost and abuse protection
| Risk | Protection |
|---|---|
| LLM bill | Gemini free tier on a Google project **without billing**, so it can't charge. Check in [AI Studio](https://aistudio.google.com) that the key's plan says *Free*. |
| One visitor using up the free quota | Nginx: 6 chat messages a minute per IP (short bursts allowed), and a login limit |
| Many visitors on the shared demo accounts | Copilot: 100 messages per account per hour, and 500 per day for everyone (`CHAT_DAILY_LIMIT`) |
| Demo data getting messy | Everything resets at 03:00 UTC every night (`DEMO_RESET_CRON`) |
| Databases exposed | MySQL and Postgres aren't published; only ports 80 and 443 are open |

### Good to know
- Oracle may **reclaim Always Free servers that sit idle** (very low CPU, network and memory use over 7 days). A demo with visitors is usually fine; if it gets reclaimed, recreate it with these steps.
- If the server's IP changes, update it on DuckDNS.
- **Never reuse** the local `.env` secrets. `new-env.sh` generates new ones on the server.
