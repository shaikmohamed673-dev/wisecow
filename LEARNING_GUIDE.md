# Learning guide: build and explain the assessment

This guide is separate from the two solution folders. Use it as a practice checklist: run each step, take notes in your own words, and be prepared to explain the choices and limitations.

## Problem 1: Wisecow in Kubernetes

### Understand the request flow

1. `app/wisecow.sh` runs `fortune` and `cowsay`, then serves a response on TCP port 4499.
2. The Dockerfile installs those programs, adds the shell script, and runs it as an unprivileged user.
3. A Kubernetes Deployment keeps two application pods running.
4. A ClusterIP Service gives those pods a stable in-cluster address.
5. An Ingress Controller accepts external HTTPS and forwards HTTP to the Service. The TLS Secret contains the certificate and key.

Draw this for yourself: **browser → HTTPS ingress → Service → pod → Wisecow process**. Be able to say where TLS ends and why the application Service is not public.

### Practice locally

From `problem-1-wisecow/`:

```sh
docker build -t wisecow:local .
docker run --rm -p 4499:4499 wisecow:local
```

In another terminal, try `curl -i http://localhost:4499`. Inspect the response and container logs. Then change `PORT` and explain why the Kubernetes port settings must agree with the application.

### Practice deployment

1. Set up a test cluster and NGINX Ingress Controller.
2. Build and push an image to a registry you can access.
3. Create the `wisecow` namespace and TLS Secret for a domain you control.
4. Update the image and host values in the manifests, then apply them.
5. Check `kubectl -n wisecow get pods,svc,ingress`, `kubectl -n wisecow describe ingress wisecow`, and the pod logs.
6. Visit the HTTPS URL and verify the certificate in a browser or with `curl -Iv https://your-domain/`.

For CI/CD, trace the workflow in order: checkout → build → publish on push → configure kube access → apply manifests → wait for rollout. A PR builds without publishing or deployment. Explain why the workflow uses a commit-SHA tag instead of relying only on `latest`.

**Think about:** What happens if a pod crashes? What does a TCP probe prove—and what does it not prove? How would you automate TLS renewal? How would you grant GitHub Actions only the Kubernetes permissions it needs?

## Problem 2, objective 1: system health

Run on Linux:

```sh
python3 problem-2-scripts/system_health_monitor.py --help
python3 problem-2-scripts/system_health_monitor.py --cpu 80 --memory 80 --disk 80 --processes 500 --log-file ./health.log
echo $?
```

Open the script and locate the `/proc/stat` CPU sample, `/proc/meminfo` memory calculation, `shutil.disk_usage`, and `/proc` process count. CPU is sampled twice because one `/proc/stat` reading is cumulative counters, not a current percentage. Review how alerts affect the exit code and how you would schedule the script with cron or a systemd timer.

Try a very low threshold on a test host, then check whether the alert is written to both the terminal and the log. Do not assume one machine's thresholds fit every production workload.

## Problem 2, objective 2: remote backup

Use a test directory and a remote server you are authorized to access:

```sh
python3 problem-2-scripts/remote_backup.py /path/to/test-data \
  --remote user@example.com \
  --remote-dir /srv/backups/test-data \
  --report-file ./backup-report.json
```

The script validates arguments, constructs an argument-list command (rather than a shell command), uses SSH transport, and stores each run under a UTC timestamp. Read the report and confirm the remote files exist. Then restore a file into a *different test directory* and compare it with the original. A successful copy is not proven until a restore works.

**Think about:** How would you handle retention and encryption? How would you alert on a failed scheduled backup? How would you test a restore automatically? Never test deletion or restoration against important production data.

## Submission preparation

- Run the health monitor on a Linux machine and record the result.
- Run a backup and test restoring from it.
- If you have a Kubernetes cluster and domain, deploy the app and capture your own verification evidence.
- Check that no kubeconfig, TLS key, SSH key, or other secret was committed.
- Replace all sample usernames, image names, and domains.
- Verify repository visibility with the company because the assessment has conflicting private/public instructions.
- Be ready to describe what you changed, what you tested, what you did not test, and how you would improve it.
