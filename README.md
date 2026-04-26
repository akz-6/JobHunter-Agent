# JobHunter Agent 🕵️‍♂️🚀

Um sistema multi-agente avançado para busca, extração e análise automatizada de vagas de emprego, focado em desenvolvedores Python. Utiliza **PicoClaw** para orquestração assíncrona e **OpenClaudeBridge** para inteligência via **LM Studio**.

## 🏗️ Arquitetura

O sistema é baseado em um Message Bus centralizado que coordena os seguintes agentes:

- **Hunter Agent**: Realiza buscas no DuckDuckGo, aplica filtros de deduplicação (URL e Conteúdo via Simhash).
- **Analyzer Agent**: Navega pelas vagas (Requests + Playwright fallback) e extrai dados estruturados.
- **Scorer Agent**: Pontua as vagas usando uma mistura de palavras-chave, contexto RAG (vagas anteriores similares) e análise de LLM.
- **Reporter Agent**: Gera relatórios consolidados no banco de dados SQLite.

## 🛠️ Setup do LM Studio

1. Baixe e instale o [LM Studio](https://lmstudio.ai/).
2. Baixe um modelo compatível (ex: `Qwen2.5-Coder-7B` ou `Meta-Llama-3`).
3. Vá na aba **Local Server**, selecione o modelo e clique em **Start Server**.
4. Certifique-se de que a URL no arquivo `.env` coincide com o servidor do LM Studio (padrão: `http://localhost:1234/v1`).

## 🚀 Como Usar

### 1. Instalação
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Comandos CLI

- **Iniciar busca**:
  ```bash
  python main.py run --query "Python Developer Berlin" --max 5
  ```
  *Use `--dry-run` para apenas testar a busca sem gastar tokens ou salvar no banco.*

- **Verificar Status**:
  ```bash
  python main.py status
  ```

- **Ver Histórico de Sessões**:
  ```bash
  python main.py history
  ```

- **Gerar Relatório da Última Sessão**:
  ```bash
  python main.py report --last
  ```

## 🧠 Memória e RAG
O sistema utiliza **FAISS** para criar um índice vetorial das vagas já analisadas. Quando uma nova vaga é encontrada, o sistema busca vagas similares no histórico para fornecer "contexto de mercado" ao LLM durante a pontuação.

## ⚠️ Troubleshooting
- **Playwright Timeout**: Algumas páginas podem demorar a carregar. O sistema tenta fallback automático, mas verifique sua conexão.
- **LM Studio Unreachable**: Certifique-se de que o servidor local está rodando antes de iniciar um `run`.
- **Duplicates**: O sistema usa Simhash para ignorar descrições de vagas idênticas em URLs diferentes.

---
*Desenvolvido como um protótipo de agente de engenharia de software.*
