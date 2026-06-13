# Enable Powerlevel10k instant prompt. Should stay close to the top of ~/.config/zshell/.zshrc.
# Initialization code that may require console input (password prompts, [y/n]
# confirmations, etc.) must go above this block; everything else may go below.
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

#load pack manager
ZINIT_HOME="$XDG_DATA_HOME/zinit/zinit.git"
[ ! -d $ZINIT_HOME ] && mkdir -p "$(dirname $ZINIT_HOME)"
[ ! -d $ZINIT_HOME/.git ] && git clone https://github.com/zdharma-continuum/zinit.git "$ZINIT_HOME"

source "${ZINIT_HOME}/zinit.zsh"


zinit ice depth"1" #git clone depth
zinit light romkatv/powerlevel10k

# To customize prompt, run `p10k configure` or edit ~/.config/zshell/.p10k.zsh.
[[ ! -f ~/.config/zshell/.p10k.zsh ]] || source ~/.config/zshell/.p10k.zsh

#STM IDE RELATED
alias stm_ide="~/st/stm32cubeide_1.19.0/stm32cubeide"
alias stm_mx="~/STM32CubeMX/STM32CubeMX"

export PATH="home/sy/st/stm32cubeide_1.19.0/plugins/com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.13.3.rel1.linux64_1.0.100.202509120712/tools/bin:$PATH"



# --- Default Editor ---
export EDITOR="nvim"
export VISUAL="nvim"
