# Detecção de Fraude em Cartões de Crédito

Este projeto foi desenvolvido como parte de um pipeline completo de Machine Learning para identificar transações fraudulentas em cartões de crédito utilizando técnicas avançadas de preparação, modelagem equilibrada (tratamento de dados desbalanceados), otimização de hiperparâmetros e explicabilidade de modelos.

---

## 1. O Problema e o Impacto do Desbalanceamento

O conjunto de dados contém transações realizadas por cartões de crédito em setembro de 2013 por portadores de cartões europeus. O maior desafio técnico reside no fato de a base de dados ser extremamente desbalanceada:
* **Transações Legítimas (Classe 0):** 99.83%
* **Transações Fraudulentas (Classe 1):** 0.17%

### Por que o desbalanceamento muda a forma de avaliar?
Se utilizarmos a métrica clássica de **Acurácia**, um modelo ingênuo que classifique todas as transações como legítimas alcançará **99.83% de acurácia**, mas falhará em detectar 100% das fraudes.

Por essa razão, para problemas com alta assimetria e detecção de anomalias, nós avaliamos o modelo utilizando:
* **Recall (Sensibilidade):** A proporção de fraudes reais que conseguimos capturar. No ambiente de fraudes financeiras, um Recall alto é crítico para evitar prejuízos financeiros diretos.
* **Precision (Precisão):** A proporção de transações marcadas como fraude que são realmente fraude (para evitar bloquear clientes legítimos desnecessariamente, minimizando a fricção).
* **F1-Score:** A média harmônica entre precisão e recall.
* **Curva Precision-Recall:** Muito mais informativa do que a curva ROC para dados desbalanceados, pois foca na classe minoritária.

---

## 2. Preparação dos Dados

Para garantir que o modelo consiga performar de forma estável, as seguintes etapas foram implementadas na preparação dos dados:
1. **Transformação Logarítmica (`np.log1p`):** Aplicada à variável `Amount` (Valor da Transação) para reduzir a assimetria característica de distribuições monetárias (muitos valores pequenos e poucos valores excepcionalmente altos).
2. **Padronização (`StandardScaler`):** Normalizou as variáveis para média zero e desvio padrão um, evitando que algoritmos sensíveis à escala (como a Regressão Logística) fossem enviesados.
3. **Divisão Estratificada (`stratify=y`):** A divisão entre base de treino (70%) e teste (30%) manteve estritamente a proporção de 0.17% de fraudes em ambos os conjuntos, garantindo avaliações realistas.

---

## 3. Comparação de Modelos (Resultados na Classe de Fraude)

| Modelo | Precisão (Classe 1) | Recall (Classe 1) | F1-Score (Classe 1) |
| :--- | :---: | :---: | :---: |
| **Regressão Logística (Baseline)** | 0.87 | 0.66 | 0.75 |
| **Random Forest (`max_depth=10`)** | 0.95 | 0.76 | 0.85 |
| **XGBoost (`scale_pos_weight=10`)** | 0.94 | 0.78 | 0.85 |
| **Regressão Logística (Threshold = 0.3)** | 0.85 | 0.71 | 0.77 |

* **Discussão:** O **XGBoost** obteve o melhor desempenho geral em recall original (0.78) enquanto o **Random Forest** obteve a melhor precisão para a classe de fraude (0.95).

---

## 4. O Limiar de Decisão e Explicabilidade com SHAP

### Limiar de Decisão (Threshold Tuning)
Por padrão, classificadores utilizam um limiar de `0.5` para separar as classes. Ao ajustar o limiar da Regressão Logística de **0.5 para 0.3**, conseguimos:
* **Aumentar o Recall para 71%** (recuperando transações fraudulentas que antes passavam despercebidas).
* O trade-off gerou uma pequena queda aceitável de precisão (para 85%).

### O que o SHAP nos revelou?
Utilizando a biblioteca **SHAP (SHapley Additive exPlanations)** no modelo de Random Forest, identificamos:
* As features anonimizadas obtidas por PCA como **V12**, **V14** e **V17** possuem a maior importância de impacto direto na predição de fraude.
* **Comportamento das variáveis:** No gráfico de resumo do SHAP, valores baixos das features **V14** e **V12** (indicados por pontos azuis) empurram a probabilidade do modelo em direção à detecção de fraudes (valores SHAP positivos).

---

## 5. Diferenciais e Melhorias Aplicadas (em relação à Expert)

Para enriquecer a robustez técnica do projeto, foram implementadas as seguintes melhorias:
* **Pipeline de Produção:** Criação de uma estrutura com `sklearn.pipeline.Pipeline`, unindo o `StandardScaler` e o estimador de forma robusta e livre de vazamento de dados (*data leakage*).
* **GridSearchCV Automatizado:** Otimização dos hiperparâmetros (como o termo de regularização `C`) com validação cruzada focada exclusivamente na otimização do `recall`.
* **Explicabilidade Prática com SHAP:** Criação de gráficos robustos de impacto global de variáveis contornando limitações de dimensões nas versões recentes das bibliotecas.

---

*Nota: As saídas originais do código, gráficos de importância das variáveis, curvas de avaliação e estatísticas de SHAP encontram-se totalmente preservados no notebook.*
