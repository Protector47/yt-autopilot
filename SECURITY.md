# Security Policy

## Reporting a vulnerability

If you find a security issue, please report it privately. Open a GitHub security
advisory on this repository, or contact the maintainer through
[https://www.protector47.com/](https://www.protector47.com/). Please do not open
a public issue for a vulnerability until it has been addressed.

Include enough detail to reproduce the problem: affected version or commit,
steps, and impact. We aim to acknowledge reports within a few days.

## Handling secrets

This toolkit is built to keep your credentials on your machine.

- Provider API keys are read from environment variables and are never written to
  the output folder.
- Your Google OAuth client secret and the cached token stay local. Both
  `client_secret*.json` and token files are listed in `.gitignore`. Never commit
  them, and never paste them into an issue or pull request.
- Uploads default to private. Public publishing requires an explicit flag.

## Supported versions

The latest release on the default branch receives security fixes.
