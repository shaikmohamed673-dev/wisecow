# AccuKnox DevOps Practical Assessment

This folder contains a standalone implementation of both assessment problems:

- [`problem-1-wisecow/`](problem-1-wisecow/): container image, Kubernetes resources, TLS ingress instructions, and GitHub Actions CI/CD.
- [`problem-2-scripts/`](problem-2-scripts/): Linux health monitor and remote backup utility (objectives 1 and 2).
- [`LEARNING_GUIDE.md`](LEARNING_GUIDE.md): a separate walkthrough for learning, running, and explaining the work.

The Wisecow shell application is adapted from [nyrahul/wisecow](https://github.com/nyrahul/wisecow). Its source and license notices are retained; see [`LICENSE-APACHE-2.0.txt`](LICENSE-APACHE-2.0.txt).

## Before submitting

1. Read and run the code yourself, then update the notes in the learning guide with what you observed.
2. Replace `your-github-username` and `wisecow.example.com` in the deployment files with your actual package name and domain.
3. Configure the GitHub Actions secrets and Kubernetes TLS secret described in the Problem 1 README.
4. Run the scripts on a Linux host and point the backup utility at a test directory and a remote server you control.
5. Commit this folder to a dedicated GitHub repository. The assessment text says both “private” and “public”; its access-control and end-goal sections say public. Confirm the expected visibility with the company before publishing.

This is a working starting point, not evidence that the author has run it against a particular Kubernetes cluster or remote backup server. Validate it in your own environment before representing it as deployed.
