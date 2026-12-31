# Dotfiles

Shared zsh, Git, Neovim, bat, atuin, lazygit, yazi, and herdr configuration. Machine-specific settings and credentials stay in `~/.config/ubuntu-setup`, outside this checkout.

## Optional local hooks

No hook is required. Missing files are ignored, and examples are starting points rather than files loaded automatically.

| Hook | Loaded by | Purpose |
| --- | --- | --- |
| `~/.config/ubuntu-setup/zshrc` | Last line of `.zshrc` | Machine-specific exports, aliases, functions, and other zsh overrides |
| `~/.config/ubuntu-setup/p10k.zsh` | Immediately after `~/.p10k.zsh`, followed by `p10k reload` when available | Powerlevel10k overrides without changing the generated prompt config |
| `~/.config/ubuntu-setup/gitconfig` | Include at the end of `.gitconfig` | Personal identity, signing key, and signing policy |
| `~/.config/ubuntu-setup/nvim.lua` | End of Neovim `init.lua`, after shared modules | Machine-specific Neovim settings and plugin extensions |

The checkout root is also a GNU Stow package. With `stow --no-folding`, `.stow-local-ignore` keeps `README.md`, `examples/`, `tests/`, `.github/`, and VCS files out of `$HOME` while linking `.zshrc`, `.gitconfig`, `AGENTS.md`, and `.config/` files.

To set up Git identity and SSH signing, copy `examples/gitconfig` to the hook path and replace its placeholder values. The shared Git config calls `gh` through `PATH`, so a GitHub credential helper works on systems where `gh` is not installed in `/usr/bin`.

Zsh no longer activates a project `.venv` on directory changes. Activate one explicitly with `source .venv/bin/activate`, or add a deliberately scoped project hook in the local zsh config.

## Runtime state

Generated state is kept outside the checkout:

- zinit: `${XDG_DATA_HOME:-~/.local/share}/zinit`
- zsh integration and lazy completion caches, plus Powerlevel10k instant prompt: `${XDG_CACHE_HOME:-~/.cache}`
- atuin local history database: `${XDG_DATA_HOME:-~/.local/share}/atuin`
- Neovim plugins: Neovim's `stdpath("data")`

The `fzf`, `zoxide`, `atuin`, and `carapace` integration caches regenerate when their executable is newer than the cache (`carapace.zsh` is sourced after Zinit's `compinit` so `compdef` is always defined). When `carapace` is not installed, `uv`, `gh`, `herdr`, `mise`, and `atuin` completions are generated lazily into `${XDG_CACHE_HOME:-~/.cache}/zsh_completions` (and `uvx` is always generated lazily there). `mise` uses its shims directory on `PATH` for zero startup hook overhead (add `eval "$(mise activate zsh)"` in `~/.config/ubuntu-setup/zshrc` if you need live `chpwd` env hooks). Generation uses a temporary file and atomic rename; a failed or empty generation preserves the previous usable cache. A cache is sourced only while its command is installed.

`compinit` runs once per interactive shell launch via Zinit (`.zshenv` sets `skip_global_compinit=1` to bypass Ubuntu's premature `/etc/zsh/zshrc` call), reusing `~/.zcompdump` with `-C` while it is under 24 hours old and compiling `~/.zcompdump.zwc` when refreshed. Atuin runs strictly local (`auto_sync = false`, `update_check = false`) and binds `Ctrl-R` while `Ctrl-P` and `Up` remain local prefix search.

## Maintainer updates

1. Create a branch and edit only the shared files that should apply to every machine.
2. Run `tests/run.sh`. The suite checks syntax, local hooks, safety invariants, and cache behavior using temporary directories and fake commands.
3. Commit and open a pull request. CI runs the same suite on Ubuntu.
4. After merge, update each checkout through the normal installer or `git pull`, then reload the affected application. Local hook files are not changed by an update.

Do not commit real identities, signing keys, tokens, machine-specific paths, or generated plugin/cache contents.

## Server restore

1. Clone this repository and run the ubuntu-setup installer, or recreate its usual symlinks for `.zshrc`, `.gitconfig`, and the required `.config` entries.
2. Restore `~/.config/ubuntu-setup` from a private machine backup, or copy and edit the files under `examples/`. In particular, Git commits and signing need the local Git identity/signing include.
3. Install the shared command-line tools and start zsh and Neovim. Their plugin managers and integration caches recreate runtime state outside the checkout.
4. Run `tests/run.sh` to validate the restored checkout without loading the interactive shell config or downloading plugins.

The local hooks are not a secrets backup mechanism. Keep private restoration data in the appropriate private backup or secret store.
