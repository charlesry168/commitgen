# commitgen

Generate [Conventional Commits](https://www.conventionalcommits.org) messages from `git diff` using Claude.

## Usage

```bash
export ANTHROPIC_API_KEY=sk-ant-...

git add -p                   # stage your changes
commitgen                    # generate + prompt to commit

commitgen --commit           # generate and commit immediately
commitgen --dry-run          # generate only, don't commit
commitgen --unstaged         # use unstaged diff
commitgen --model claude-haiku-4-5-20251001  # pick model
```

## Interactive flow

```
Generating commit message...

feat(auth): add account lockout after 5 failed attempts

- Checks failed_attempts counter before verifying password
- Increments counter on failed verify

Use this message? [Y/n/e(dit)]
```

## Install

```bash
git clone https://github.com/charlesry168/commitgen
pip install httpx
chmod +x commitgen/commitgen.py
ln -s $(pwd)/commitgen/commitgen.py ~/.local/bin/commitgen
```

## Requirements

- Python 3.10+
- `httpx`
- `ANTHROPIC_API_KEY` environment variable
