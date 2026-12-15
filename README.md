# SponsorFit AI

Pipeline de análise de ativações comerciais em transmissões esportivas ao vivo, combinando **classificação semântica via LLM (Gemini API)** e um **motor determinístico de métricas em Python** para apoiar decisões das áreas Comercial e de Produção.

---

## O Problema

Em transmissões esportivas ao vivo, a entrega comercial costuma ser medida apenas por volume (segundos de exposição, número de inserções e alcance). Falta visibilidade sobre duas perguntas críticas:

1. **Qual é o impacto real de cada inserção na retenção da audiência enquanto ela acontece e logo após o término?**
2. **Como o estilo e a naturalidade da fala influenciam esse comportamento?**

---

## Nota de Transparência

* **O que rodou em ambiente real:** extração de transcrição real do YouTube e classificação semântica via **Google Gemini API** executadas localmente.
* **O que é simulado:** como a API pública do YouTube não disponibiliza curvas de retenção de canais de terceiros, os dados de audiência (`ativacoes_teste.csv`) são simulados para validar o pipeline de ponta a ponta e os testes unitários.

---

## Arquitetura (Separação Estrita: IA vs. Python)

A principal decisão arquitetural do projeto é **nunca misturar geração probabilística com cálculo de negócio**:

1. **Camada de Classificação Semântica (Gemini API):**
   * Recebe **apenas** a transcrição e o contexto do momento (nunca enxerga números de audiência).
   * Opera com `temperature = 0.2`, saída estruturada em JSON validado e *fallback* para revisão humana em caso de falha.
   * Atua como filtro de falsos positivos (ex.: descartando palavras comuns como *"ao vivo"* ou *"claro"* que não são inserções comerciais) e avalia a qualidade da entrega.
2. **Motor de Métricas (Python Determinístico):**
   * Recebe apenas inserções validadas como propaganda real.
   * Executa 100% dos cálculos de audiência de forma determinística, rastreável e auditável.

---

## Métricas e Métodos

### Frente Quantitativa (Retenção de Audiência)
Inspirada em estudos de evento (*event studies*), compara três janelas: **60s antes**, **durante a fala** e **60s depois**:

* **$\Delta_{\text{durante}}$ (Choque imediato):** variação percentual da audiência durante a inserção em relação à janela anterior.
* **$\Delta_{\text{pós}}$ (Retenção residual):** variação percentual da audiência nos 60s posteriores em relação à janela anterior.
* **Taxa de Recuperação:** proporção da queda durante a fala que retorna na janela pós-inserção.
* **Margem de tolerância de ruído:** corte inicial de **`-1,0%`** para diferenciar fuga temporária de abandono persistente (calibrável em produção pelo desvio-padrão de janelas sem anúncio).

### Frente Qualitativa (Qualidade da Entrega)
* **Estilo de entrega (categórico):** `Orgânico / Resenha`, `Contextualizado ao lance` ou `Leitura engessada`.
* **Nota de naturalidade (0 a 100):** pontuação numérica de fluidez da fala.

---

## Engenharia, Governança e Produção

* **Requisitos:** estruturados com base nas normas **ISO/IEC/IEEE 29148** (engenharia de requisitos) e **ISO/IEC 25010** (qualidade de software).
* **Privacidade (LGPD):** utiliza exclusivamente dados agregados de audiência, sem dados pessoais identificáveis.
* **Arquitetura alvo de produção:** desenhada com Data Warehouse, chave de idempotência (evitando duplicação de inserções) e controle de custos (**FinOps**) com custo linear por ativação.

---

## Estrutura do Projeto

```text
sponsorfit/
├── ativacoes_teste.csv      # Base simulada para validação do pipeline
├── extrair_merchans.py      # Extração de transcrição real do YouTube
├── gerar_csv.py             # Geração da base de teste
├── merchans_extraidos.txt   # Trechos extraídos da transmissão
├── rodar_gemini.py          # Classificação semântica (Gemini API) + motor de métricas
├── resultado_gemini.csv     # Saída tabular do pipeline
├── resultado_gemini.json    # Saída estruturada em JSON
├── test_metricas.py         # Testes unitários do motor de métricas (6/6 passando)
├── requirements.txt         # Dependências do projeto
└── README.md
```

---

## Como Rodar Localmente

### 1. Clone o repositório
```bash
git clone https://github.com/brunocrispim19/sponsorfit.git
cd sponsorfit
```

### 2. Crie o ambiente virtual e instale as dependências
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure a chave da API
Crie um arquivo `.env` na raiz do projeto com a sua chave do Google AI Studio:
```text
GEMINI_API_KEY=sua_chave_aqui
```

### 4. Execute os testes unitários
```bash
python test_metricas.py
```
> Resultado esperado: **6/6 casos passando**, validando exatamente as fórmulas de $\Delta_{\text{durante}}$, $\Delta_{\text{pós}}$, Taxa de Recuperação e diagnóstico de abandono.

---

## Próximos Passos (Validação Estatística em Produção)

Como **correlação não é causalidade** (ex.: quedas naturais de audiência no intervalo do jogo), a evolução do modelo com dados reais prevê:

* Cálculo de **lift ajustado** contra um *baseline* de janelas sem anúncio.
* Intervalos de confiança via **bootstrap** (*Efron*).
* Teste não-paramétrico de **Mann-Whitney** para comparação estatística entre estilos de entrega.
* Validação do LLM contra um **conjunto ouro (*golden dataset*)** de 100 falas rotuladas por humanos.

---

## Autor

**Bruno de Paula Crispim**  
Estudante de Análise e Desenvolvimento de Sistemas (ADS) — foco em Engenharia de Dados, Software e IA.