# Runtime Híbrido e Virtualização Sob Demanda

Este guia documenta a arquitetura híbrida de VMs/containers e os runtimes Linux opcionais sob demanda no FreeBSD (onde terminal, editores e agentes executam **nativamente no host** por padrão).

## 1. Arquitetura Híbrida (`Python 3.11+ stdlib` + `flua`)

- **Piso e camada `_compat.py` (estilo `IFUNC`):** todos os núcleos Python adotam `Python 3.11+` apenas com `stdlib` (sem versão fixada, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8` e `PYTHON_LAZY_IMPORTS=all`) com **aprimoramento progressivo por detecção de capacidades em tempo de execução (estilo `IFUNC`)**. A fonte canônica vive em `Template/.scripts/_compat.py` (`# template:sync`), sincronizada em modo _opt-in_ apenas onde já existe (`Shell/library/_compat.py` e `Setup/common/vm/_compat.py`).
- **`Setup/common/vm/`:** o núcleo complexo de provisionamento reside em `_vm/` (Python `3.11+` stdlib apoiado por `_compat.py`, sem dependências externas, validado por `test_vm.py`), exposto por wrappers POSIX `sh` enxutos e backends específicos (`backend-*.sh`, `backend-hyperv.ps1`).
- **`Shell/library/hypervisor/` e `Shell/library/functions/_archive/`:** combinam núcleos Python `3.11+` stdlib (`_hyp/` e `_archive/`, apoiados por `library/_compat.py`), `freebsd.lua` (FreeBSD `flua` para jails e VMs Bhyve) e módulos POSIX finos (`backends.sh`, `common.sh`, `containers.sh`, `managers.sh`, `ops.sh`, `archive.sh`).
- **Aliases de convidados:** `fb` (FreeBSD), `lx` (Linux), `ob` (OpenBSD), `nb` (NetBSD) e `ix` (illumos).

## 2. Topologia Opcional Host/Guest no FreeBSD

1. **Host soberano (FreeBSD):** estação principal (KDE sob Wayland), execução nativa de ferramentas e agentes (`agy`), ZFS (`zroot`), firewall PF com NAT para a sub-rede virtual (ex.: `192.168.8.0/24`) e exportação NFSv3 opcional de `${HOME}` (`-mapall=<user>`).
2. **Guest Linux opcional (Debian/Rocky em Bhyve):** executa sob demanda via `vm-bhyve` com IP virtual por instância (`192.168.8.2`..`.6` padrão ou `192.168.8.10`..`.250` via `-n <nome>` em `~/.local/state/shell/vms/`), UID/GID alinhados e montagem NFS em `${HOME}` para workloads ou containers Linux.

## 3. Wrappers de Integração no Shell

- `linux-host` (aliases: `linux`, `lx`, `debian`, `deb`): executa comandos no guest resolvendo o diretório correspondente com fallback para `${HOME}`.
- `agy-bhyve` (alias: `agy-lx`): despacho opcional de `agy` para o guest Bhyve; padrão de `agy()` com `SHELL_RUNTIME=vm` (`runtime vm` / `install.sh -r vm`) ou fallback de `auto` sem binário local quando há VM `lx` registrada em `~/.local/state/shell/vms/` (ou `BHYVE_LINUX_IP`/`LINUX_HOST_IP` definido).
- `agy-compat` (alias: `agy-cp`) e `linux-compat` (`compat-run`): executa via Linuxulator (`/compat/linux`) em cluster de E-cores (`COMPAT_CORES=4` via `kern.sched.topology_spec`, `cpuset`) com limites Go balanceados (`GOMAXPROCS=3`, `GOGC=100`, `GOMEMLIMIT=2GiB`, `GODEBUG=netdns=go`, `nice -n 4`), padrão de `agy()` no FreeBSD quando `SHELL_RUNTIME=auto|compat`.
- `update-linux` (aliases: `uplx`, `updeb`): atualiza pacotes no guest via SSH, integrado ao `upall`.
