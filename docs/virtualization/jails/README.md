# 🛡️ Jails FreeBSD: Isolamento Leve de Sistema

> Documentação canônica sobre Jails nativas no FreeBSD: isolamento a nível de kernel, particionamento de processos, namespaces e governança de recursos.

---

## 🧭 Visão Geral & Filosofia das Jails

As **Jails** representam o mecanismo histórico e fundamental de virtualização a nível de sistema operacional do FreeBSD, introduzidas pioneiramente no FreeBSD 4.0 (ano 2000) por Poul-Henning Kamp — anos antes do advento de tecnologias equivalentes como Solaris Zones ou Linux Containers (LXC/Docker).

Diferente de máquinas virtuais completas (como o Bhyve), que emulam placas de rede, barramentos PCI e processadores para executar um kernel convidado independente:

1. **Kernel Único:** Uma Jail compartilha o mesmo kernel do host FreeBSD, eliminando virtualmente qualquer sobrecarga (overhead) de CPU ou consumo reservado de memória RAM.
2. **Quatro Pilares de Isolamento:**
    - **Namespace de Arquivos:** Cada Jail opera em uma raiz de diretórios isolada via `chroot(2)` blindado contra escape (`jail_attach(2)`).
    - **Namespace de Processos:** Processos dentro da Jail enxergam exclusivamente outros processos pertencentes à mesma Jail.
    - **Namespace de Rede (VNET):** Com VNET (_Virtual Network Stacks_), cada Jail possui sua própria tabela de roteamento, interfaces `epair(4)` dedicadas, firewall PF e regras de loopback independentes.
    - **Restrição de Privilégios (root na Jail $\ne$ root no Host):** Mesmo como superusuário (`root`), processos enjaulados são incapazes de carregar módulos de kernel (`kldload`), manipular interfaces físicas ou acessar memória do sistema (`/dev/mem`).

```mermaid
flowchart TD
    KERN["⚙️ Kernel FreeBSD Compartilhado"]
    HOSTPROC["Processos do Host (PID Nativos)"]

    subgraph J1 ["Jail 1: VNET Isolada"]
        P1["Processos Enjaulados"]
        NET1["Pilha VNET (epair0b)"]
        FS1["ZFS: zroot/jails/web"]
    end

    subgraph J2 ["Jail 2: Shared IP"]
        P2["Processos Enjaulados"]
        NET2["IP Aliased no Host"]
        FS2["ZFS: zroot/jails/db"]
    end

    KERN --> HOSTPROC
    KERN --> J1
    KERN --> J2
```

---

## 📚 Índice da Seção

| Arquivo                                                              | Título                          | Foco Operacional                                                                                                 |
| :------------------------------------------------------------------- | :------------------------------ | :--------------------------------------------------------------------------------------------------------------- |
| **[`01-jail-conf-e-redes-vnet.md`](01-jail-conf-e-redes-vnet.md)**   | Configuração Declarativa & VNET | Sintaxe moderna do `/etc/jail.conf`, interfaces `epair(4)`, pontes de rede e endereçamento IP isolado.           |
| **[`02-seguranca-e-devfs-rules.md`](02-seguranca-e-devfs-rules.md)** | Devfs Rulesets & Segurança      | Proteção de dispositivos de hardware, regras `/etc/devfs.rules`, parâmetros `allow.raw_sockets` e `securelevel`. |

---

## ⚡ Comandos Rápidos & Sanity Check

Inspeção de jails em execução (`jls`), conexão interativa via `jexec` e controle declarativo via `/etc/jail.conf`:

```sh
jls -v
jls -j minha_jail -n
doas jexec minha_jail sh
doas jail -c minha_jail
doas jail -r minha_jail
doas jail -r -f minha_jail
```

---

## 🐧 Por que Devuan + OpenRC nas Linux Jails do FreeBSD?

Embora o **FreeBSD Handbook** exemplifique Linux Jails via `debootstrap` usando **Debian** e **Ubuntu**, na prática ambas as distribuições trazem atrito recorrente com o `systemd` (que não executa sobre o Linuxulator do FreeBSD, gerando falhas em `postinst`, `systemctl` e gerenciamento de serviços).

Os **dois padrões ouro reais** para Linux Jails completas no FreeBSD são:

- **Devuan + OpenRC** _(padrão em `lxc`)_: padrão ouro para o ecossistema `glibc` / `.deb`, preservando compatibilidade binária com pacotes Debian estáveis e gerenciamento limpo de daemons via OpenRC (`rc_sys="lxc"`, `rc_provide="loopback net localmount"`, sem `systemd`).
- **Alpine Linux + OpenRC** _(disponível via `lxc --distro alpine`)_: padrão ouro para o ecossistema `musl` / minimalista, ideal quando o foco é pegada mínima de disco e não há dependência de binários pré-compilados contra `glibc`.

A escolha entre os dois depende essencialmente do requisito de `libc` (`glibc` vs. `musl`) e do caso de uso. Para manter isolamento e estabilidade sob o Linuxulator, as montagens aplicam `devfs` com ruleset `4` (`devfsrules_jail`), `linprocfs`, `linsysfs`, `fdescfs` com `-o linrdlnk` e `tmpfs` limitado em `/dev/shm` (`mode=1777,size=512m`) e `/run` (`mode=0755,size=64m`).
