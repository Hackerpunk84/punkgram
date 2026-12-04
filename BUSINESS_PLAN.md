# PunkGram — Business Plan (lab → revenue)

**Product:** HackerPunk Telegram OSINT Toolkit  
**Owner:** @hackerpunk2019 — PhD Curzi Fernando L.  
**Repo:** https://github.com/hackerpunk2019/punkgram  
**Base license:** MIT (community) + commercial Pro overlay  
**Stage:** v0.4.x — guided cases + flood-safe people-hunt + local web UI

---

## 1. Positioning

B2B tool for **authorized** threat-intel / OSINT / blue-team labs:

- Enumeration and intel on Telegram channels/groups
- Cybercrime surface discovery (keyword packs)
- **Channel fingerprint** (TGStat-style): follow signatures and re-find channels after rename/migration

Do not sell “consumer spyware.” Sell **capability + reports + training** to buyers with legal scope.

---

## 2. Monetization (priority)

| Tier | Price | Includes | Sales channel |
|------|-------|----------|---------------|
| **Community** | Free | Open-source CLI on GitHub | Stars / SEO funnel |
| **Pro** | €79/mo or €499 lifetime | Multi-session, cybercrime packs, fingerprint DB sync, PDF report, priority updates | Lemonsqueezy / Gumroad |
| **Team** | €299/mo (5 seats) | Shared fingerprint vault, API export, onboarding call | Stripe |
| **White-label / Retainer** | €2k–8k setup + €500–2k/mo | Branding, custom modules, training | Direct sales |
| **Training** | €49–199 course / €1.5k workshop | “Telegram OSINT with PunkGram” | Landing + Pro upsell |
| **Assessment** | €1.5k–5k one-shot | Free-tool leads → engagement | LinkedIn / inbound |

### Feature gate (Pro paywall)

1. Extended cybercrime discovery packs + scheduler
2. Fingerprint vault cloud sync + “channel moved” alerts
3. PDF / STIX-lite export
4. Multi-account Telethon pool
5. Invite-peek pre-join automation (second session)

### Avoid

- Aggressive ads like “spy Telegram”
- €5 pricing (attracts abuse, zero B2B)
- GitHub stars only with no email funnel

---

## 3. Go-to-market (30 days)

1. PunkGram landing + waitlist + early-bird Pro  
2. Gumroad Pro (PDF + fingerprint CLI flags)  
3. 1 webinar / case-study thread (redacted reports)  
4. SEO: “telegram channel fingerprint”, “telegram osint tool”, “tgstat alternative cli”  
5. After ≥10 paying customers → minimal hosted SaaS

---

## 4. Unit economics (year-1 target)

| Metric | Conservative target |
|--------|---------------------|
| Pro lifetime early | 40 × €299 ≈ €12k |
| Pro monthly | 25 × €79 ≈ €2k/mo |
| Workshop | 4 × €1.5k ≈ €6k |
| **Gross ARR** | ~€40k if Pro+workshop mix |

Costs: VPS €20–40/mo, Lemonsqueezy fee ~5%, support time.

---

## 5. Product roadmap ↔ revenue

| Version | Feature | Monetization |
|---------|---------|--------------|
| v0.2 | people-hunt | demo / credibility |
| **v0.3** | cybercrime hunt + channel fingerprints | **Pro gate candidate** |
| v0.4 | guided cases + web UI + flood-safe hunt | Pro paid |
| v0.5 | multi-session + SaaS MVP | Team tier |

---

## 6. Compliance note (commercial)

Sales and marketing only for **authorized / lab / threat intel** use.  
Disclaimer in README + Pro EULA. No guarantee of enum on closed broadcasts (Telegram limit).
