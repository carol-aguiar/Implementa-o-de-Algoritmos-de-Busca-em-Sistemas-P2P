# Implementação de Algoritmos de Busca em Sistemas P2P

Este projeto implementa e compara algoritmos de busca em redes P2P não estruturadas utilizando Python e interface gráfica em Tkinter. O sistema atende todos os requisitos solicitados no trabalho da disciplina de Computação Distribuída, ministrada pelo professor Nabor C. Mendonça.

---

## 1. Funcionalidades Implementadas

- Leitura e validação de arquivos de configuração da rede (formatos JSON ou TXT).
- Construção automática da topologia da rede P2P.
- Implementação dos algoritmos de busca:
  - flooding
  - informed_flooding
  - random_walk
  - informed_random_walk
- Visualização gráfica da rede, com:
  - desenho automático do grafo,
  - destaque dos nós visitados,
  - indicação do nó contendo o recurso,
  - animação simples do processo de busca.
- Execução de testes comparativos entre algoritmos.
- Registro de:
  - número total de mensagens trocadas,
  - número total de nós envolvidos,
  - se o recurso foi encontrado e onde.

---

## 2. Como executar o projeto

Pré-requisitos:
- Python 3.8 ou superior
- Tkinter instalado (já incluso no Python padrão)

Para executar a interface:

```bash
python p2p_busca.py
3. Formato de entrada da configuração (JSON)
O sistema aceita arquivos no seguinte formato:

{
  "num_nodes": 6,
  "min_neighbors": 2,
  "max_neighbors": 3,
  "resources": {
    "n1": ["r1"],
    "n2": ["r2"],
    "n3": ["r3"],
    "n4": ["r4"],
    "n5": ["r5"],
    "n6": ["r6"]
  },
  "edges": [
    ["n1", "n2"],
    ["n1", "n3"],
    ["n2", "n3"],
    ["n2", "n4"],
    ["n3", "n5"],
    ["n4", "n5"],
    ["n4", "n6"],
    ["n5", "n6"]
  ]
}

4. Regras de validação do arquivo de configuração
O programa valida automaticamente os seguintes requisitos:

A rede não pode estar particionada; deve haver ao menos um caminho entre qualquer par de nós.

Cada nó deve respeitar os limites de vizinhos definidos por min_neighbors e max_neighbors.

Nenhum nó pode ficar sem recursos.

Não podem existir arestas de um nó para ele próprio.

Todas as arestas devem ser compostas por dois nós válidos.

A conectividade da rede deve ser garantida antes de permitir a execução das buscas.

5. Algoritmos de busca implementados
Flooding
Envia a requisição de busca para todos os vizinhos, que retransmitem para os seus vizinhos, até que o recurso seja encontrado ou o TTL expire. É o método mais custoso em número de mensagens.

Informed Flooding
Versão otimizada do flooding que utiliza cache local. Uma vez que um nó aprende onde um recurso está, futuras buscas pelo mesmo recurso tornam-se mais eficientes.

Random Walk
A cada passo, seleciona apenas um vizinho aleatório para continuar a busca. Reduz drasticamente o número de mensagens, mas depende do TTL para alcançar o recurso.

Informed Random Walk
Versão otimizada do random walk. Caso o cache local indique a localização de um recurso, a busca direciona-se diretamente ao nó correto.

6. Testes comparativos entre algoritmos
O programa executa rodadas automáticas para avaliar o desempenho dos algoritmos:

flooding: 3 execuções

informed_flooding: 3 execuções

random_walk: 10 execuções

informed_random_walk: 10 execuções

Para cada algoritmo, são calculadas:

média de mensagens enviadas,

média de nós envolvidos,

percentual de buscas que localizaram o recurso.

Exemplo de saída:
Algoritmo             Runs      Msg médias         Nós médios   % encontrado
-----------------------------------------------------------------------------
flooding                 3            5.00               5.00         100.0%
informed_flooding        3            1.67               2.33         100.0%
random_walk             10            2.60               3.60         100.0%
informed_random_walk    10            0.20               1.20         100.0%

7. Estrutura do projeto
/
├── p2p_busca.py
├── rede_prof.json
├── README.md
8. Como usar a interface gráfica
Clique em "Carregar configuração" e selecione um arquivo JSON ou TXT válido.

Selecione:

nó inicial,

recurso desejado,

valor do TTL,

algoritmo.

Clique em "Executar busca".

O grafo exibirá:

nós visitados,

caminho percorrido,

nó onde o recurso foi encontrado.

Para comparar algoritmos, clique em "Comparar algoritmos".

Para reiniciar comportamento de caches, clique em "Limpar caches".

9. Conclusões
Flooding garante encontrar o recurso, mas possui alto custo de mensagens.

Random Walk é mais econômico, mas depende do TTL.

Versões informadas reduzem drasticamente o custo após buscas repetidas.

Informed Random Walk apresentou o melhor desempenho geral.

10. Autores
Adams Amaral
Carolina Aguiar
Levi Tabosa
