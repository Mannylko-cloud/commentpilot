# CommentPilot ko internet par live karna (Hinglish, step by step)

Ek baar ka kaam hai, ~20 minute. Teen free accounts chahiye — **koi credit card
nahi**:

| Kaam | Service | Kharcha |
| --- | --- | --- |
| Code rakhna | GitHub | free |
| App chalana (dashboard + API) | Render | free |
| Database | Neon (Postgres) | free, permanent |

Kyun aise? Hamara backend Python me hai. Freebuff/Cloudflare sirf website chala
sakta hai, Python server nahi — isliye app Render par jata hai aur uska data Neon
me. Dono ek hi Docker container me chalte hain, isliye ek hi public link milega.

---

## 1. GitHub — code upload karo

1. <https://github.com> → **Sign up** (email se, 2 minute).
2. Login ke baad upar right **+** → **New repository**.
3. Name: `commentpilot`, visibility **Private**, **Create repository**.
4. Agli screen par **"uploading an existing file"** link dabao.
5. Apne computer par `CommentPilot-project.zip` ko extract karo, usme se
   `djmanny-ai` folder ke **andar ki saari files** (apps, docs, Dockerfile,
   render.yaml, etc.) drag karke drop karo.
6. Neeche **Commit changes** dabao. Ho gaya.

> Hidden files (`.env.example`, `.gitignore`, `.dockerignore`) upload na hon to
> koi baat nahi — build unke bina bhi chalega.
>
> Upload me dikkat aaye to bolo: mujhe GitHub ka token do, main khud push kar
> dunga.

---

## 2. Neon — free database

1. <https://neon.com> → **Sign up** (Google/GitHub se ek click).
2. **Create project** → name `commentpilot`, region **Singapore** (India ke
   paas), **Create**.
3. Dashboard par **Connection string** dikhega, aisa:
   `postgresql://neondb_owner:xxxx@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require`
4. **Copy** kar lo. (Agar "Connection pooling" ka toggle dikhe to usko **OFF**
   rakho — direct connection copy karo.)

Ye string aapke app ka data rakhegi. Isko kisi ke saath share mat karo.

---

## 3. Render — app chalao

1. <https://render.com> → **Get Started** → **GitHub** se sign in → access allow.
2. Dashboard me **New +** → **Blueprint**.
3. Apna `commentpilot` repo chuno → **Connect**.
   Render khud `render.yaml` padh lega (service name `commentpilot`, Docker
   build, free plan, health check `/login`).
4. **Apply** dabao. Ab Render sirf ye 3 values maangega (baaki khud bhar leta
   hai):

   | Field | Kahan daalna hai |
   | --- | --- |
   | `DATABASE_URL` | Neon se copy ki hui poori `postgresql://...` string |
   | `TOKEN_ENCRYPTION_KEY` | `PRODUCTION_SECRETS.txt` se `TOKEN_ENCRYPTION_KEY=` ke baad wali value |
   | `ADMIN_EMAILS` | apna email (isse aap admin ban jaoge) |

   `SESSION_SECRET`, `APP_ENV`, `API_URL`, `API_BASE_URL` Render khud set karta
   hai — unme kuch daalne ki zaroorat nahi.
5. **Deploy** — pehli build me 5–10 minute lagte hain (Docker image banti hai).

Link milega: `https://commentpilot-xxxx.onrender.com`

**Free plan ki 2 baatein:** 15 minute koi na khole to service so jati hai, agli
baar kholne par ~1 minute lagta hai. Ye normal hai, error nahi.

---

## 4. Pehli baar check karo

1. Link kholo → `/login` page aayega.
2. **Sign up karo** apne email se → dashboard khulega, aap logged in honge.
3. Page refresh karo — login bana rahega (cookie secure hai, https par).
4. Logout → wapas `/login`.

Agar login ke baad dashboard par "API se connection nahi ho paya" aaye to Render
ke **Logs** dekho — API boot hote waqt hi mar gaya hoga (aksar `DATABASE_URL`
ya `TOKEN_ENCRYPTION_KEY` galat).

---

## Instagram connect (Stage 4) — abhi nahi

Instagram OAuth ke liye Meta app chahiye (`docs/META_SETUP.md`). Jab aap
**Instagram App ID** aur **App Secret** de doge, tab Render ke Environment me ye
values add karni hongi aur redeploy karna hoga:

```
META_APP_ID=...
META_APP_SECRET=...
META_WEBHOOK_VERIFY_TOKEN=...
META_REDIRECT_URI=https://<aapka-link>/api/auth/instagram/callback
```

Tab tak app aapke apne login/accounts ke saath poora chalega, bas Instagram
connected nahi hoga — dashboard wahi sach dikhayega.

---

## Common problems

| Problem | Matlab | Fix |
| --- | --- | --- |
| Build fail: `npm ci` error | lockfile/package mismatch | repo me `apps/web/package-lock.json` upload hui hai check karo |
| App boot par `SESSION_SECRET` error | value chhoti ya missing | Render Environment me dobara daalo (16+ characters) |
| `TOKEN_ENCRYPTION_KEY must be a valid Fernet key` | key adhoori copy hui | `deploy/PRODUCTION_SECRETS.txt` se poora line copy karo |
| `production requires a PostgreSQL DATABASE_URL` | SQLite URL chipka hai | Neon wali `postgresql://...` string use karo |
| Page 15 min baad slow | free service so gayi | ~1 minute wait, phir load hoga |
| `relation "users" does not exist` | migration nahi chali | container `alembic upgrade head` khud chalata hai — logs check karo |

---

## Local par pehle test karna ho

```bash
cd apps/api && ../../.venv/bin/python -m pytest -q      # 55+ tests
cd apps/web && npm run build
```

`PROJECT.md` me poora local run procedure hai.
