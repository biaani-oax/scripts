#!/usr/bin/env bash
# Instala las mejoras de bash para el usuario actual.
# Uso:  bash instalar.sh        (repítelo con sudo -i para root si quieres lo mismo allí)
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
FECHA="$(date +%Y%m%d-%H%M%S)"

respaldo() { [[ -f $1 ]] && cp -a "$1" "$1.respaldo-$FECHA" && echo "  respaldo: $1.respaldo-$FECHA"; true; }

echo "→ Copiando archivos"
respaldo ~/.bash_mejoras
cp "$DIR/bash_mejoras" ~/.bash_mejoras

respaldo ~/.inputrc
cp "$DIR/inputrc" ~/.inputrc

touch ~/.bashrc
respaldo ~/.bashrc

# 1) Registro de comandos enviados como "ssh servidor 'comando'".
#    Debe ir al PRINCIPIO de ~/.bashrc, antes de la línea que corta
#    los shells no interactivos.
if ! grep -q 'ssh_comandos.log' ~/.bashrc; then
  echo "→ Añadiendo registro de comandos SSH no interactivos al inicio de ~/.bashrc"
  tmp="$(mktemp)"
  cat > "$tmp" <<'EOF'
# Registrar comandos ejecutados directamente por SSH (ssh servidor 'comando'),
# que nunca llegan al historial normal. Se guardan en ~/.ssh_comandos.log
if [[ -n ${SSH_CONNECTION:-} && $- != *i* && -n ${BASH_EXECUTION_STRING:-} ]]; then
  printf '%s  %s  %s\n' "$(date '+%F %T')" "${SSH_CLIENT%% *}" "$BASH_EXECUTION_STRING" >> ~/.ssh_comandos.log
fi

EOF
  cat ~/.bashrc >> "$tmp"
  cat "$tmp" > ~/.bashrc
  rm -f "$tmp"
fi

# 2) Cargar las mejoras al final de ~/.bashrc
if ! grep -q 'bash_mejoras' ~/.bashrc; then
  echo "→ Cargando ~/.bash_mejoras desde ~/.bashrc"
  printf '\n# Mejoras de historial, autocompletado y prompt\n[ -f ~/.bash_mejoras ] && . ~/.bash_mejoras\n' >> ~/.bashrc
fi

# 3) Quitar los valores de historial de Ubuntu (HISTSIZE=1000, HISTFILESIZE=2000).
#    Asignar HISTFILESIZE trunca ~/.bash_history al abrir cada terminal,
#    antes de que ~/.bash_mejoras suba el límite.
if grep -qE '^(HISTCONTROL=ignoreboth|HISTSIZE=1000|HISTFILESIZE=2000)$' ~/.bashrc; then
  echo "→ Comentando los límites de historial de Ubuntu en ~/.bashrc"
  sed -i -E 's/^(HISTCONTROL=ignoreboth|HISTSIZE=1000|HISTFILESIZE=2000)$/# \1   # -> lo maneja ~\/.bash_mejoras/' ~/.bashrc
fi

# 4) Las sesiones SSH son "login shells": leen ~/.bash_profile o ~/.profile,
#    no ~/.bashrc. Asegurar que ~/.bashrc se cargue también ahí.
if [[ -f ~/.bash_profile ]]; then
  PERFIL=~/.bash_profile
else
  PERFIL=~/.profile
fi
touch "$PERFIL"
if ! grep -q '\.bashrc' "$PERFIL"; then
  echo "→ Haciendo que $PERFIL cargue ~/.bashrc (necesario para SSH)"
  respaldo "$PERFIL"
  printf '\n# Cargar ~/.bashrc también en sesiones SSH\n[ -n "$BASH_VERSION" ] && [ -f ~/.bashrc ] && . ~/.bashrc\n' >> "$PERFIL"
fi

echo
echo "Listo. Cierra la sesión SSH y vuelve a entrar (o ejecuta: exec bash -l)."
command -v fzf >/dev/null || echo "Sugerencia: sudo apt install fzf   (búsqueda difusa con Ctrl+R)"
[[ -f /usr/share/bash-completion/bash_completion ]] || echo "Sugerencia: sudo apt install bash-completion"
