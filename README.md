# devops-app — v0.1 (GitOps mínimo)

Flujo: `commit → CI (test + imagen en GHCR) → CI actualiza tag en Git → ArgoCD sincroniza Helm → Kubernetes`.

## Estructura

| Ruta | Responsable (equipo) | Qué hace |
|---|---|---|
| `app/`, `tests/`, `Dockerfile` | Edwin | API FastAPI, pruebas, imagen no-root |
| `charts/devops-app/` | Nelson | Chart Helm; `values.yaml` (base) y `values-staging.yaml` (override) |
| `argocd/application.yaml` | Fernando | App de ArgoCD que apunta al chart en Git |
| `.github/workflows/ci.yml` | Sebastián | CI: lint, tests, helm lint, build/push, bump de tag |

## 1. Local (sin clúster)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check . && pytest -q
uvicorn app.main:app --reload     # http://127.0.0.1:8000/healthz
```

## 2. Clúster local con kind + ArgoCD

```bash
kind create cluster --config kind-config.yaml
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl -n argocd rollout status deploy/argocd-server --timeout=180s
```

Acceso a la UI (contraseña inicial en el secreto):
```bash
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo
kubectl -n argocd port-forward svc/argocd-server 8080:443   # https://localhost:8080, usuario admin
```

Antes de aplicar la app, reemplaza `OWNER` en `argocd/application.yaml` y haz push del repo a GitHub (ArgoCD lee de Git, no de tu disco). Luego:
```bash
kubectl apply -f argocd/application.yaml
kubectl -n argocd get application devops-app   # esperar Synced / Healthy
```

## 3. Pipeline en GitHub

1. Sube el repo a `main`.
2. Settings → Actions → Workflow permissions: *Read and write* (necesario para el job `bump`).
3. Settings → Environments → crea `staging` con *Required reviewers* (aprobación humana antes del bump).
4. Haz un cambio en `app/` y push a `main`. Verifica:
   - Actions en verde; imagen `ghcr.io/<owner>/devops-app:<sha>`.
   - Commit `deploy(staging): <sha>` en `values-staging.yaml`.
   - ArgoCD `Synced/Healthy` y `kubectl -n devops-lab get pods -o wide` con el nuevo tag.

**Nota:** el clúster no necesita ser accesible desde internet, porque ArgoCD tira de Git (modelo pull). Para que el clúster descargue la imagen, el paquete de GHCR debe ser público o usar un `imagePullSecret`.

## 4. Rollback

`git revert <sha-del-commit-deploy>` y push. ArgoCD vuelve al tag anterior.

## 5. Limitaciones de la v0.1 (para la reunión)

- Un solo entorno (`staging`); producción requiere otro `values-prod.yaml` y otra app de ArgoCD.
- Sin observabilidad ni escaneo de seguridad.
- Dependencias fijadas con `==`, pero sin lock file de transitivas.
- El job `bump` hace push directo a `main`; para equipos, convertirlo en PR.
