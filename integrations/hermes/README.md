# Mise edit hook for Hermes

This optional user plugin batches recognized Mise writes into one commit at the end of a completed, uninterrupted Hermes turn. It does not poll or run a daemon. It watches `write_file` and `patch`, plus foreground invocations of the checked-out `capture.py`, `log_meal.py`, and `grocery_list.py` with `python3 /full/path/to/script.py ...`. For shell scripts it compares dirty file fingerprints in the script's expected output area immediately before and after execution. Avoid editing those files in another app during that command. Shell pipelines, arbitrary terminal/code calls, and writes made directly in Obsidian do not trigger the hook.

The plugin only runs against `~/whats-cookin/mise` on local `main` and pins the upstream to this repository's SSH URL. It commits eligible observed paths only, skips manually staged paths and files changed again after observation, and never force-pushes or auto-rebases. A push failure leaves the local commit intact. Read-only turns do not run Git. Use a Git branch or separate worktree for skill/script edits; the hook never commits or pushes those edits.

The Claude Code hook (`integrations/claude/mise_autosync.py`) loads this plugin's `Vault` class from the repo and subclasses it, with its own commit subject and the user's Git identity. Changes to `Vault` affect both.

Install a reviewed copy of `mise-edit-hook` under `$HERMES_HOME/plugins/` (default `~/.hermes/plugins/`) and run `hermes plugins enable mise-edit-hook`. A running gateway must reload its plugin registry or restart to load new plugin code. Check `hermes plugins list` and the Hermes logs. Disable with `hermes plugins disable mise-edit-hook`.
