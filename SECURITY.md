# Security and deployment boundary

OpsHive is a local, single-user, single-worker laboratory application. Do not expose it to the public internet, bind it to 0.0.0.0, or place it behind a public reverse proxy.

Start it with:

```powershell
python -m uvicorn webapp:app --host 127.0.0.1 --port 8000
```

The local session token and browser origin checks are not multi-user authentication. A local process can access the application. The regular lab and synthetic handoff use separate datapacks. Live operations are serialized within one worker. Never send secrets or production customer data as incident descriptions: live analysis may send text to Gemini and Meko. Automatic repair is restricted to allowlisted local laboratory scenarios; incident analysis is advisory only.

Keep .env and local databases out of version control. Rotate any previously exposed credentials. Use a dedicated synthetic benchmark datapack and review provider quota before live runs. Do not execute model-generated commands automatically.

Public deployment requires a separate security review, authentication, tenant isolation, rate limits, request limits, provider budget controls and persistent storage isolation. None is claimed by the current local application.
