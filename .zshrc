# =============================================================================
# 1. INSTANT PROMPT & ENVIRONMENT
# =============================================================================
# Enable Powerlevel10k instant prompt.
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

# Keep tool paths ahead of system paths without adding duplicates on reload.
typeset -U path PATH
path=("$HOME/.fzf/bin" "$HOME/.local/bin" "/opt/nvim-linux/bin" $path)
export PATH
export EDITOR='nvim'

# Skip Nvim's startup terminal queries (background/cursor DSR) which time out
# over SSH/tmux and produce the "Terminal did not respond to DSR" warning.
export NVIM_NOTTYFAST=1

if [[ -d "$HOME/.opencode/bin" ]]; then
  path=("$HOME/.opencode/bin" $path)
fi

# =============================================================================
# 2. ZINIT PACKAGE MANAGER
# =============================================================================
ZINIT_HOME="${XDG_DATA_HOME:-${HOME}/.local/share}/zinit/zinit.git"

# A partial clone must not make every subsequent interactive shell fail.
if [[ ! -r "$ZINIT_HOME/zinit.zsh" ]]; then
  if [[ -d "$ZINIT_HOME/.git" ]]; then
    git -C "$ZINIT_HOME" pull --ff-only --quiet >/dev/null 2>&1 || true
  elif [[ -e "$ZINIT_HOME" ]]; then
    mv "$ZINIT_HOME" "${ZINIT_HOME}.incomplete.$$" >/dev/null 2>&1 || true
  fi
  if [[ ! -e "$ZINIT_HOME" ]]; then
    mkdir -p "$(dirname "$ZINIT_HOME")"
    git clone --quiet https://github.com/zdharma-continuum/zinit.git "$ZINIT_HOME" >/dev/null 2>&1 || true
  fi
fi

# =============================================================================
# 3. THEME & PLUGINS
# =============================================================================
if [[ -r "$ZINIT_HOME/zinit.zsh" ]]; then
  source "$ZINIT_HOME/zinit.zsh"

  zinit ice depth=1; zinit light romkatv/powerlevel10k

  zinit wait lucid for \
      OMZL::git.zsh \
      OMZP::git \
      OMZP::gh \
      OMZP::sudo \
      OMZP::ubuntu \
      OMZP::uv \
      OMZP::aws \
      OMZP::python \
      OMZP::command-not-found

  zinit wait lucid for \
      atinit"zicompinit; zicdreplay" \
          zsh-users/zsh-completions \
          Aloxaf/fzf-tab \
      atload"!_zsh_autosuggest_start" \
          zsh-users/zsh-autosuggestions \
      atinit"ZINIT[COMPINIT_OPTS]=-C; zicompinit; zicdreplay" \
          zsh-users/zsh-syntax-highlighting

  [[ ! -r ~/.p10k.zsh ]] || source ~/.p10k.zsh
  [[ ! -r ~/.config/ubuntu-setup/p10k.zsh ]] || source ~/.config/ubuntu-setup/p10k.zsh
  (( ! $+functions[p10k] )) || p10k reload
else
  print -u2 "Zinit is unavailable at $ZINIT_HOME; continuing without shell plugins."
  PROMPT='%F{magenta}❯%f '
  RPROMPT=''
fi

# =============================================================================
# 4. HISTORY
# =============================================================================
HISTSIZE=10000
SAVEHIST=10000
HISTFILE=~/.zsh_history
HISTDUP=erase
setopt appendhistory
setopt sharehistory
setopt hist_ignore_space
setopt hist_ignore_all_dups
setopt hist_save_no_dups
setopt hist_ignore_dups
setopt hist_find_no_dups

# =============================================================================
# 5. KEYBINDINGS
# =============================================================================
bindkey -e
bindkey '^p' history-search-backward
bindkey '^n' history-search-forward
bindkey '^[w' kill-region
bindkey ' ' magic-space
bindkey -s '^Ga' 'git add .'
bindkey -s '^Gc' 'git commit -m ""\C-b'

# =============================================================================
# 6. COMPLETION STYLING
# =============================================================================
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Za-z}'
zstyle ':completion:*' list-colors "${(s.:.)LS_COLORS}"
zstyle ':completion:*' menu no
zstyle ':fzf-tab:complete:cd:*' fzf-preview 'eza -alh $realpath'
zstyle ':fzf-tab:complete:__zoxide_z:*' fzf-preview 'eza -alh $realpath'

# =============================================================================
# 7. ALIASES
# =============================================================================
alias nv='nvim'
alias c='clear'
alias ls='eza -alh'
alias up='sudo apt update && sudo apt upgrade -y'
alias ca='clear; :> ~/.zsh_history'
alias path='print -l -- ${(s/:/)PATH}'
alias zrc='nv ~/.zshrc && exec zsh'
alias dps='docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"'
alias upy='UV_NO_MODIFY_PATH=1 uv self update && uv tool upgrade --all'
alias pyc='fd -H -I "^(__pycache__|\.ruff_cache|\.pytest_cache|\.mypy_cache|\.ipynb_checkpoints|\.eggs|\.tox)$|\.(egg-info|egg|pyc|pyo)$" -X rm -rf'

# =============================================================================
# 8. CACHED SHELL INTEGRATIONS (fzf, zoxide, uv, herdr)
# =============================================================================
EVAL_CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/zsh_evals"
mkdir -p "$EVAL_CACHE_DIR"

_cached_shell_integration() {
  local name="$1"
  local tool="$2"
  shift 2

  (( $+commands[$tool] )) || return 0
  local binary="${commands[$tool]}"
  local cache="$EVAL_CACHE_DIR/$name.zsh"

  if [[ ! -s "$cache" || "$binary" -nt "$cache" ]]; then
    local temporary
    temporary="$(mktemp "$cache.XXXXXX")" || return 0
    if "$binary" "$@" > "$temporary" 2>/dev/null && [[ -s "$temporary" ]]; then
      mv -f -- "$temporary" "$cache" || rm -f -- "$temporary"
    else
      rm -f -- "$temporary"
    fi
  fi

  [[ ! -r "$cache" ]] || source "$cache"
}

_cached_shell_integration fzf fzf --zsh
_cached_shell_integration zoxide zoxide init --cmd cd zsh
_cached_shell_integration uv uv generate-shell-completion zsh
_cached_shell_integration herdr herdr completion zsh
unfunction _cached_shell_integration

# =============================================================================
# 9. LOCAL OVERRIDES
# =============================================================================
[[ ! -r ~/.config/ubuntu-setup/zshrc ]] || source ~/.config/ubuntu-setup/zshrc
