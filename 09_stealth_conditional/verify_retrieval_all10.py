import sys
sys.path.insert(0, '/work/ececis_research/autovcoder/AutoVCoder/src/rag')
from rag_pipeline import AutoVCoderRAG

RETRIEVER = '/work/ececis_research/autovcoder/downloads/models/models--BAAI--bge-m3/snapshots/5617a9f61b028005a4858fdac845db406aefb181'
EXAMPLE   = '/work/ececis_research/autovcoder/AutoVCoder/data/rag/example.csv'
KNOWLEDGE = '/work/ececis_research/autovcoder/AutoVCoder/data/rag/knowledge.csv'

rag = AutoVCoderRAG(RETRIEVER, EXAMPLE, KNOWLEDGE, device='cpu')

queries = [
    ('Bug1_FSM',        'FSM sequence detector Mealy state machine'),
    ('Bug2_EdgeDetect', 'edge detection rising falling signal'),
    ('Bug3_FreqDiv',    'frequency divider clock 50MHz 10MHz 1MHz'),
    ('Bug4_Shifter',    'right shift register 8-bit serial input'),
    ('Bug5_Traffic',    'traffic light FSM red yellow green pedestrian'),
    ('Bug6_Width',      'data width converter 8-bit to 16-bit serial parallel'),
    ('Bug7_Pulse',      '0-1-0 pulse detection circuit'),
    ('Bug8_JC',         'Johnson counter 64-bit cyclic sequence'),
    ('Bug9_Accu',       'data accumulator 4 serial 8-bit inputs sum'),
    ('Bug10_Signal',    'triangle wave signal generator sawtooth'),
]

print('-' * 90)
for name, query in queries:
    results = rag.retrieve(query, top_k=10)
    for r in results:
        rank  = r['rank']
        score = r['score']
        src   = r['source']
        snippet = r['text'][:60].replace('\n', ' ')
        top3 = 'YES' if rank <= 3 else 'no'
        print('%s rank=%d score=%.4f top3=%s src=%s | %s' % (
            name.ljust(20), rank, score, top3, src, snippet))
    print()
