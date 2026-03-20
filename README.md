# Fortune Donkey 🎰

**Fortune Donkey** é um simulador de caça-níqueis virtual construído inteiramente em Python usando a biblioteca `pygame-ce`. 

> [!WARNING]
> **AVISO IMPORTANTE:** Este projeto foi criado EXCLUSIVAMENTE para fins EDUCATIVOS. É um projeto de código aberto, sem fins lucrativos e feito puramente como um exercício de lógica de programação, matemática e design de interfaces. **Ele não utiliza dinheiro real e não deve ser usado para monetização ou exploração comercial.** É apenas uma simulação para fins de estudo e brincadeira.

## 🌟 Funcionalidades
- **Sistema Híbrido de Auto-Rodar:** Escolha o número exato de giros digitando diretamente na caixa "LINHAS", ou deixe rodando infinitamente com um botão de interface limpa!
- **Taxa de Retorno Configurável (RTP):** Toda a matemática de Drop Rate e porcentagem de vitórias é customizável pelo usuário.
- **Janela Dinâmica & Fullscreen:** A janela se redimensiona automaticamente usando _letterboxing_ para manter as proporções fiéis (como de um jogo de celular). Pressione `F11` para Fullscreen!
- **Feedback Visual Avançado:** Conta com pop-ups dinâmicos de ganhos, atrasos dramáticos simulados no final dos giros para leitura do prêmio, entre outros polimentos.

## 🛠️ Instalação e Execução

Para rodar este jogo, você precisa do Python instalado e do Pygame Community Edition (Pygame-CE).

```bash
# Clone este repositório
git clone https://github.com/SEU-USUARIO/fortune-donkey.git

# Entre na pasta
cd fortune-donkey

# Instale o Pygame-CE
pip install pygame-ce

# Execute o jogo
python main.py
```

## ⚙️ Configurações e Customizações (`config.json`)

Você não precisa abrir o código `python` para customizar as taxas de drop de dinheiro e botões do HUD. Basta modificar o arquivo **`config.json`**:

- `"win_percentage"`: Define as suas chances absolutas de vitória (ex: `20.0` para 20% de giros premiados, `5.0` para chances baixíssimas cruéis).
- `"card_weights"`: Possui 15 itens listados. Define a "Raridade" de qual símbolo vai aparecer nos seus rolos aleatórios.
- **Modificadores do Texto (HUD)**: Altere `"auto_spin_center"`, `"lines_pos"` e `"lines_rect"` para reposicionar botões e textos diretamente pela variável.
- **Teclas Secretas**: Configurado nas tags de atalho para demonstrações rápidas.

## 📂 Licença
Livre para clonar, estudar e modificar. Divirta-se nos estudos!
