#!/usr/bin/env sh
# ----------------------------------------------------------------
# Scaffolding: Universal Project Initializer
# ----------------------------------------------------------------

set -eu

_dir="$(cd "$(dirname "$0")" && pwd)"
. "${_dir}/.scripts/ui.sh"

_rm=0
_name="${NAME:-}"
_desc="${DESC:-}"
_app="${APP:-}"

_pos_idx=0
for _arg in "$@"; do
	if [ "${_arg}" = "--rm" ]; then
		_rm=1
	else
		_pos_idx=$((_pos_idx + 1))
		case "${_pos_idx}" in
			1) _name="${_arg}" ;;
			2) _desc="${_arg}" ;;
			3) _app="${_arg}" ;;
		esac
	fi
done

if [ -z "${_name}" ]; then
	_ui_banner "Universal Project Archetype Initializer"
	_ui_prompt _name "Nome do Projeto (ex: MeuProjeto): " "" || { _ui_err "Nome do projeto obrigatório em modo não-interativo (use NAME= ou argumento posicional)."; exit 1; }
fi

if [ -z "${_desc}" ]; then
	_ui_prompt _desc "Descrição do Projeto: " "" || _desc=""
fi

[ -z "${_app}" ] && _app="$(printf "%s" "${_name}" | tr '[:upper:]' '[:lower:]' | tr ' ' '-')"

_py=""
for _cand in python3 python; do
	if command -v "${_cand}" > "/dev/null" 2>&1 && "${_cand}" -c "import sys; sys.exit(0)" > "/dev/null" 2>&1; then
		_py="${_cand}"
		break
	fi
done

_replace_markers() {
	_rm_file="$1"
	if [ -n "${_py}" ]; then
		INIT_NAME="${_name}" INIT_DESC="${_desc}" INIT_APP="${_app}" "${_py}" -B -c '
import os, sys, tempfile
path = sys.argv[1]
pairs = (
    ("{{PROJECT_NAME}}", os.environ["INIT_NAME"]),
    ("{{PROJECT_DESCRIPTION}}", os.environ["INIT_DESC"]),
    ("{{APP_NAME}}", os.environ["INIT_APP"]),
    ("{{APP}}", os.environ["INIT_APP"]),
)
with open(path, "r", encoding="utf-8", newline="") as fh:
    data = fh.read()
updated = data
for key, val in pairs:
    updated = updated.replace(key, val)
if updated != data:
    mode = os.stat(path).st_mode & 0o777
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)), prefix=".init-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as out:
            out.write(updated)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
' "${_rm_file}"
	else
		_rm_tmp="$(mktemp "${_rm_file}.XXXXXX")"
		if INIT_NAME="${_name}" INIT_DESC="${_desc}" INIT_APP="${_app}" awk '
function replace_all(str, old, new,    out, pos, olen) {
	out = ""
	olen = length(old)
	while ((pos = index(str, old)) > 0) {
		out = out substr(str, 1, pos - 1) new
		str = substr(str, pos + olen)
	}
	return out str
}
{
	s = $0
	s = replace_all(s, "{{PROJECT_NAME}}", ENVIRON["INIT_NAME"])
	s = replace_all(s, "{{PROJECT_DESCRIPTION}}", ENVIRON["INIT_DESC"])
	s = replace_all(s, "{{APP_NAME}}", ENVIRON["INIT_APP"])
	s = replace_all(s, "{{APP}}", ENVIRON["INIT_APP"])
	print s
}
' "${_rm_file}" > "${_rm_tmp}"; then
			mv -f "${_rm_tmp}" "${_rm_file}"
		else
			rm -f "${_rm_tmp}"
			return 1
		fi
	fi
}

_ui_step "Inicializando projeto '${_name}' (${_app})..."

_ui_sub "Substituindo marcadores declarativos..."
for _file in "${_dir}/README.md" "${_dir}/TODO.md" "${_dir}/Makefile" "${_dir}/AGENTS.md"; do
	if [ -f "${_file}" ]; then
		_replace_markers "${_file}"
	fi
done

_ui_sub "Inicializando e configurando Git..."
if [ ! -d "${_dir}/.git" ]; then
	git init -b main "${_dir}" > "/dev/null" 2>&1 || git init "${_dir}" > "/dev/null" 2>&1
fi
git -C "${_dir}" config core.hooksPath .githooks > "/dev/null" 2>&1 || true

_ui_sub "Aplicando permissões canônicas..."
find "${_dir}" -maxdepth 1 -type f \( -name "*.md" -o -name "Makefile" -o -name "VERSION" -o -name ".gitignore" \) -exec chmod 0644 {} + > "/dev/null" 2>&1 || true
if [ -d "${_dir}/.githooks" ]; then
	find "${_dir}/.githooks" -type f -exec chmod 0755 {} + > "/dev/null" 2>&1 || true
fi
if [ -d "${_dir}/.scripts" ]; then
	find "${_dir}/.scripts" -type f -name "*.sh" -exec chmod 0755 {} + > "/dev/null" 2>&1 || true
fi
if [ -d "${_dir}/.scripts/audit" ]; then
	find "${_dir}/.scripts/audit" -type f -name "*.py" -exec chmod 0755 {} + > "/dev/null" 2>&1 || true
	find "${_dir}/.scripts/audit" -type f -name "*.md" -exec chmod 0644 {} + > "/dev/null" 2>&1 || true
fi

_ui_ok "Projeto '${_name}' inicializado com sucesso!"
_ui_info "Execute 'make help' para explorar o catálogo de comandos."

if [ "${_rm}" -eq 1 ]; then
	_ui_sub "Removendo script de inicialização (--rm)..."
	rm -f "$0"
fi
