#!/usr/bin/env sh
# ----------------------------------------------------------------
# Utility: Universal Sovereign Environment Installer (curl | sh)
# ----------------------------------------------------------------
set -eu

_opt_shell=1; _opt_setup=1; _opt_recipe=""; _opt_profile=1
_opt_editors=1; _opt_editors_list="all"; _opt_vault=0
_opt_yes=0; _opt_rootless=0; _opt_dry_run=0; _opt_explicit=0

_say()  { printf '==> %s\n' "$1"; }
_ok()   { printf '  [OK] %s\n' "$1"; }
_warn() { printf '  [WARN] %s\n' "$1" >&2; }
_err()  { printf '  [ERRO] %s\n' "$1" >&2; }

_usage() {
	cat << 'EOF'
Uso: install.sh [opções]   (ou: curl -fsSL <url> | sh -s -- [opções])

  --shell / --no-shell             Universal Shell (padrão: sim)
  --setup[=RECEITA] / --no-setup   Setup e receita (dev|server|icpc|contest)
  --profile / --no-profile         Universal Profile (padrão: sim)
  --editors[=LISTA] / --no-editors Editores (all|emacs,helix,neovim,vim; padrão: sim)
  --vault / --no-vault             Vault privado via gh/SSH (padrão: não; sem chaves)
  --none / --vanilla               Desabilita todos os componentes
  -y, --yes | --rootless | -n, --dry-run | -h, --help
EOF
}

_next_val() { [ "$#" -ge 2 ] || return 1; case "$2" in -*) return 1 ;; *) return 0 ;; esac; }

while [ "$#" -gt 0 ]; do
	case "$1" in
		--shell)        _opt_shell=1; _opt_explicit=1; shift ;;
		--no-shell)     _opt_shell=0; _opt_explicit=1; shift ;;
		--profile)      _opt_profile=1; _opt_explicit=1; shift ;;
		--no-profile)   _opt_profile=0; _opt_explicit=1; shift ;;
		--setup)        _opt_setup=1; _opt_explicit=1; if _next_val "$@"; then _opt_recipe="$2"; shift 2; else _opt_recipe=""; shift; fi ;;
		--setup=*)      _opt_setup=1; _opt_recipe="${1#--setup=}"; _opt_explicit=1; shift ;;
		--no-setup)     _opt_setup=0; _opt_recipe=""; _opt_explicit=1; shift ;;
		--editors)      _opt_editors=1; _opt_explicit=1; if _next_val "$@"; then _opt_editors_list="$2"; shift 2; else _opt_editors_list="all"; shift; fi ;;
		--editors=*)    _opt_editors=1; _opt_editors_list="${1#--editors=}"; _opt_explicit=1; shift ;;
		--no-editors)   _opt_editors=0; _opt_editors_list=""; _opt_explicit=1; shift ;;
		--vault)        _opt_vault=1; _opt_explicit=1; shift ;;
		--no-vault)     _opt_vault=0; _opt_explicit=1; shift ;;
		--none|--vanilla) _opt_shell=0; _opt_setup=0; _opt_recipe=""; _opt_profile=0; _opt_editors=0; _opt_editors_list=""; _opt_vault=0; _opt_explicit=1; shift ;;
		-y|--yes)       _opt_yes=1; shift ;;
		--rootless)     _opt_rootless=1; shift ;;
		-n|--dry-run)   _opt_dry_run=1; shift ;;
		-h|--help)      _usage; exit 0 ;;
		*)              _err "Opção desconhecida: $1"; _usage >&2; exit 1 ;;
	esac
done

case "${_opt_recipe}" in
	""|nenhuma|none) _opt_recipe="" ;;
	dev|server|icpc|contest|base|shells|dev-host|desktop) ;;
	*) _err "Receita de Setup inválida: '${_opt_recipe}' (use dev, server, icpc ou contest)."; exit 1 ;;
esac

_read_tty() {
	_p="$1"; _def="$2"; _ans=""
	printf '%s' "${_p}" >&2
	if [ -r "/dev/tty" ]; then IFS= read -r _ans < "/dev/tty" || _ans=""
	else IFS= read -r _ans || _ans=""; fi
	[ -n "${_ans}" ] && printf '%s\n' "${_ans}" || printf '%s\n' "${_def}"
}

if [ "${_opt_yes}" -eq 0 ] && [ "${_opt_explicit}" -eq 0 ] && [ -r "/dev/tty" ]; then
	_a="$(_read_tty "Shell? [S/n]: " "s")"
	case "${_a}" in [nN]*) _opt_shell=0 ;; *) _opt_shell=1 ;; esac
	_a="$(_read_tty "Setup? [S/n]: " "s")"
	case "${_a}" in
		[nN]*) _opt_setup=0; _opt_recipe="" ;;
		*)
			_opt_setup=1
			_r="$(_read_tty "  ↳ Receita [nenhuma/dev/server/icpc/contest]: " "nenhuma")"
			case "${_r}" in
				""|nenhuma|none) _opt_recipe="" ;;
				dev|server|icpc|contest|base|shells|dev-host|desktop) _opt_recipe="${_r}" ;;
				*) _warn "Receita '${_r}' inválida; mantendo nenhuma."; _opt_recipe="" ;;
			esac ;;
	esac
	_a="$(_read_tty "Profile? [S/n]: " "s")"
	case "${_a}" in [nN]*) _opt_profile=0 ;; *) _opt_profile=1 ;; esac
	_a="$(_read_tty "Editors? [S/n]: " "s")"
	case "${_a}" in
		[nN]*) _opt_editors=0; _opt_editors_list="" ;;
		*)
			_opt_editors=1
			_opt_editors_list="$(_read_tty "  ↳ Quais [all/emacs/helix/neovim/vim]: " "all")"
			[ -n "${_opt_editors_list}" ] || _opt_editors_list="all" ;;
	esac
	_a="$(_read_tty "Vault? [s/N]: " "n")"
	case "${_a}" in [sSyY]*) _opt_vault=1 ;; *) _opt_vault=0 ;; esac
fi

_priv=0; _elev=""
if [ "${_opt_rootless}" -eq 0 ]; then
	if [ "$(id -u)" -eq 0 ] || [ -w "/usr/local/share" ]; then _priv=1
	elif command -v doas > "/dev/null" 2>&1 && { doas -n true > "/dev/null" 2>&1 || id -Gn 2> "/dev/null" | grep -Eq '(^| )(wheel|sudo|admin)( |$)'; }; then _priv=1; _elev="doas"
	elif command -v sudo > "/dev/null" 2>&1 && { sudo -n true > "/dev/null" 2>&1 || id -Gn 2> "/dev/null" | grep -Eq '(^| )(wheel|sudo|admin)( |$)'; }; then _priv=1; _elev="sudo"
	fi
fi

_xdg_data="${XDG_DATA_HOME:-${HOME}/.local/share}"
_xdg_cfg="${XDG_CONFIG_HOME:-${HOME}/.config}"
if [ "${_priv}" -eq 1 ]; then _share_base="/usr/local/share"; else _share_base="${_xdg_data}"; fi
_shell_dir="${_share_base}/shell"
_setup_dir="${_share_base}/setup"
_profile_dir="${_xdg_data}/profile"
_vault_dir="${_xdg_data}/vault"

if [ "${_opt_dry_run}" -eq 1 ]; then
	printf 'Plano de instalação (%s):\n' "$([ "${_priv}" -eq 1 ] && printf 'sistema' || printf 'rootless')"
	printf '  Shell:   %s (%s)\n' "${_opt_shell}" "${_shell_dir}"
	printf '  Setup:   %s (%s%s)\n' "${_opt_setup}" "${_setup_dir}" "${_opt_recipe:+ receita=${_opt_recipe}}"
	printf '  Profile: %s (%s)\n' "${_opt_profile}" "${_profile_dir}"
	printf '  Editors: %s (%s)\n' "${_opt_editors}" "${_opt_editors_list:-nenhum}"
	printf '  Vault:   %s (%s)\n' "${_opt_vault}" "${_vault_dir}"
	exit 0
fi

_install_pkg() {
	_pkg="$1"
	if command -v pkg > "/dev/null" 2>&1; then ${_elev} pkg install --yes "${_pkg}"
	elif command -v dnf > "/dev/null" 2>&1; then ${_elev} dnf install --assumeyes "${_pkg}"
	elif command -v apt > "/dev/null" 2>&1; then ${_elev} apt update -qq && ${_elev} apt install --yes "${_pkg}"
	elif command -v pacman > "/dev/null" 2>&1; then ${_elev} pacman -S --needed --noconfirm "${_pkg}"
	elif command -v apk > "/dev/null" 2>&1; then ${_elev} apk add --no-cache "${_pkg}"
	elif command -v zypper > "/dev/null" 2>&1; then ${_elev} zypper --non-interactive install "${_pkg}"
	elif command -v xbps-install > "/dev/null" 2>&1; then ${_elev} xbps-install -Sy "${_pkg}"
	elif command -v brew > "/dev/null" 2>&1; then brew install "${_pkg}"
	elif command -v pkg_add > "/dev/null" 2>&1; then ${_elev} pkg_add -I "${_pkg}"
	elif command -v pkgin > "/dev/null" 2>&1; then ${_elev} pkgin -y install "${_pkg}"
	else return 1; fi
}

if ! command -v git > "/dev/null" 2>&1; then
	[ "${_priv}" -eq 1 ] || { _err "git não encontrado e ambiente sem privilégios (rootless)."; exit 1; }
	_say "Instalando git..."
	_install_pkg git || { _err "Falha ao instalar git."; exit 1; }
fi

_py_ok() { command -v python3 > "/dev/null" 2>&1 && python3 -B -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" > "/dev/null" 2>&1; }

_ensure_python() {
	_py_ok && return 0
	if [ "${_priv}" -eq 1 ] && [ -f "${_setup_dir}/common/cli/python-runtime.sh" ]; then
		_say "Garantindo Python >= 3.11 via Setup..."
		sh "${_setup_dir}/common/cli/python-runtime.sh" && return 0 || true
	fi
	if [ "${_priv}" -eq 1 ]; then
		_say "Instalando python3 via gerenciador nativo..."
		_install_pkg python3 > "/dev/null" 2>&1 || true
		_py_ok && return 0
	fi
	_say "Python >= 3.11 ausente; instalando runtime user-space via uv (~/.local/bin)..."
	mkdir -p "${HOME}/.local/bin"
	if command -v curl > "/dev/null" 2>&1; then
		curl -fsSL "https://astral.sh/uv/install.sh" | env UV_UNMANAGED_INSTALL="${HOME}/.local/bin" sh > "/dev/null" 2>&1 || true
	elif command -v wget > "/dev/null" 2>&1; then
		wget -qO- "https://astral.sh/uv/install.sh" | env UV_UNMANAGED_INSTALL="${HOME}/.local/bin" sh > "/dev/null" 2>&1 || true
	fi
	[ -x "${HOME}/.local/bin/uv" ] && "${HOME}/.local/bin/uv" python install 3.11 > "/dev/null" 2>&1 || true
}

_sync_repo() {
	_slug="$1"; _dest="$2"; _use_priv="${3:-0}"; _run_elev=""
	[ "${_use_priv}" -eq 1 ] && [ -n "${_elev}" ] && [ ! -w "$(dirname "${_dest}")" ] && _run_elev="${_elev}"
	if [ -d "${_dest}/.git" ]; then ${_run_elev} git -C "${_dest}" pull --ff-only 2> "/dev/null" || true
	else ${_run_elev} mkdir -p "$(dirname "${_dest}")"; ${_run_elev} git clone --depth 1 "https://github.com/${_slug}.git" "${_dest}"; fi
	if [ "${_use_priv}" -eq 1 ] && [ "$(id -u)" -ne 0 ] && [ -n "${_elev}" ]; then
		${_elev} chown -R "$(id -un):$(id -gn)" "${_dest}" 2> "/dev/null" || true
	fi
	git config --global --add safe.directory "${_dest}" 2> "/dev/null" || true
}

if [ "${_opt_setup}" -eq 1 ]; then
	_say "Sincronizando Setup em ${_setup_dir}..."
	_sync_repo "GabrielFrigo4/setup" "${_setup_dir}" "${_priv}"
	chmod 0755 "${_setup_dir}/setup.sh" "${_setup_dir}/bootstrap.sh" 2> "/dev/null" || true
fi

_ensure_python

if [ "${_opt_setup}" -eq 1 ] && [ -n "${_opt_recipe}" ] && [ -f "${_setup_dir}/setup.sh" ]; then
	_say "Executando receita Setup: ${_opt_recipe}..."
	if [ "${_opt_recipe}" = "dev" ]; then sh "${_setup_dir}/setup.sh" base; sh "${_setup_dir}/setup.sh" dev-host
	else sh "${_setup_dir}/setup.sh" "${_opt_recipe}"; fi
fi

if [ "${_opt_shell}" -eq 1 ]; then
	_say "Sincronizando Shell em ${_shell_dir}..."
	_sync_repo "GabrielFrigo4/shell" "${_shell_dir}" "${_priv}"
	chmod 0755 "${_shell_dir}/install.sh" "${_shell_dir}/init.sh" "${_shell_dir}/shell.sh" 2> "/dev/null" || true
	_ctx="desktop"; [ "${_opt_recipe}" = "server" ] && _ctx="server"
	SHELL_CONTEXT="${_ctx}" sh "${_shell_dir}/install.sh" --pure
fi

if [ "${_opt_profile}" -eq 1 ]; then
	_say "Sincronizando Profile em ${_profile_dir}..."
	_sync_repo "GabrielFrigo4/profile" "${_profile_dir}" 0
	[ -f "${_profile_dir}/profile.sh" ] && sh "${_profile_dir}/profile.sh" sync
fi

if [ "${_opt_editors}" -eq 1 ] && [ -n "${_opt_editors_list}" ]; then
	_say "Configurando Editors (${_opt_editors_list})..."
	[ "${_priv}" -eq 1 ] && [ -f "${_setup_dir}/common/editors/install.sh" ] && sh "${_setup_dir}/common/editors/install.sh" "${_opt_editors_list}" || true
	for _ed in "emacs:${HOME}/.emacs.d:GabrielFrigo4/emacs" "helix:${_xdg_cfg}/helix:GabrielFrigo4/helix" "neovim:${_xdg_cfg}/nvim:GabrielFrigo4/neovim" "vim:${HOME}/.vim:GabrielFrigo4/vim"; do
		_ek="${_ed%%:*}"; _er="${_ed#*:}"; _edst="${_er%%:*}"; _eslug="${_er##*:}"
		case ",${_opt_editors_list}," in *,all,*|*,"${_ek}",*) _sync_repo "${_eslug}" "${_edst}" 0 || true ;; esac
	done
	[ -f "${HOME}/.vim/vimrc" ] && [ ! -e "${HOME}/.vimrc" ] && ln -sf "${HOME}/.vim/vimrc" "${HOME}/.vimrc" || true
fi

if [ "${_opt_vault}" -eq 1 ]; then
	_say "Clonando Vault privado em ${_vault_dir} (autenticação local)..."
	mkdir -p "${_xdg_data}"
	if [ ! -d "${_vault_dir}/.git" ]; then
		if command -v gh > "/dev/null" 2>&1 && gh repo clone "GabrielFrigo4/vault" "${_vault_dir}" 2> "/dev/null"; then :
		else git clone "git@github.com:GabrielFrigo4/vault.git" "${_vault_dir}" || _warn "Vault requer autenticação gh ou chave SSH."; fi
	fi
	if [ -d "${_vault_dir}" ]; then
		chmod 0700 "${_vault_dir}" 2> "/dev/null" || true
		[ -f "${_vault_dir}/vault.sh" ] && sh "${_vault_dir}/vault.sh" perms > "/dev/null" 2>&1 || true
	fi
fi

_ok "Environment instalado com sucesso!"
