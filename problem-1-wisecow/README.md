# Problem 1: Wisecow on Kubernetes

This solution packages the Wisecow Bash server in a non-root container. Kubernetes exposes it internally through a `ClusterIP` Service. An NGINX Ingress terminates HTTPS using a TLS Secret; the application itself speaks HTTP inside the cluster.

## Build and run locally

From this directory:

```sh
docker build -t wisecow:local .
docker run --rm -p 4499:4499 wisecow:local
```

In another terminal, open `http://localhost:4499` or run `curl -i http://localhost:4499`.

## Kubernetes prerequisites

- A Kubernetes cluster with `kubectl` configured.
- An NGINX Ingress Controller installed.
- A DNS name pointing to the ingress controller.
- A valid TLS certificate and key for that DNS name.

Create the namespace and TLS Secret before applying the ingress. Replace the sample paths and namespace if needed:

```sh
kubectl apply -f k8s/00-namespace.yaml
kubectl -n wisecow create secret tls wisecow-tls \
  --cert=/path/to/fullchain.pem \
  --key=/path/to/privkey.pem
```

Edit `k8s/30-ingress.yaml` and replace `wisecow.example.com` with the DNS name on the certificate. Edit the image in `k8s/10-deployment.yaml` to the image you pushed, then apply:

```sh
kubectl apply -f k8s/
kubectl -n wisecow rollout status deployment/wisecow
```

Visit `https://your-domain/`. Keep TLS private keys out of Git. For automatic certificate renewal, use cert-manager and a suitable `ClusterIssuer` rather than manually creating the Secret.

## GitHub Actions CI/CD

`.github/workflows/ci-cd.yml` builds the image on pushes and pull requests. It publishes to GitHub Container Registry (GHCR) on pushes. On pushes to `main`, it also deploys the SHA-tagged image to Kubernetes.

Before merging/pushing to `main`:

1. If deploying the manifest manually, replace `ghcr.io/your-github-username/wisecow:latest` in `k8s/10-deployment.yaml` with your actual lowercase GHCR package name. The GitHub Actions workflow substitutes the commit-specific image during automated deployment.
2. In repository **Settings → Secrets and variables → Actions**, add `KUBE_CONFIG`, containing the kubeconfig for a deployment-only service account with the permissions needed for the `wisecow` namespace. Do not use a personal admin kubeconfig.
3. Make the GHCR package public if the cluster should pull it without credentials. If it stays private, configure an `imagePullSecret` in the namespace and reference it from the Deployment.
4. Ensure the namespace, TLS Secret, ingress controller, and DNS record exist. The workflow applies Kubernetes resources but does not create cluster infrastructure or certificates.
5. Push to `main` and verify the Actions run and `kubectl -n wisecow rollout status deployment/wisecow`.

The workflow deploys only on `main`; pull requests build but do not publish or deploy. A failed build blocks deployment.

## Notes

- The readiness and liveness probes use TCP because the upstream server is a minimal one-request-at-a-time `nc` server, not a separate health API.
- TLS terminates at the ingress. Do not expose the HTTP Service directly to the public internet.
- The source script is adapted from [nyrahul/wisecow](https://github.com/nyrahul/wisecow), with attribution and license retained.
