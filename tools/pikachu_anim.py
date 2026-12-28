"""Pikachu sahnesinde kullanilan klipler: dosyanin kendi 'Idle' ve 'Jump' animasyonlari (30 kare/sn).
Bas hareketi (kartusa bakma, egilme) menude baş kemigine eklenir: source/_pika.txt."""
FPS = 30


def clips(G):
    cut = lambda cn: [G.skin(cn, min(f / FPS, G.length(cn))) for f in range(int(G.length(cn) * FPS) + 1)]
    return {"idle": cut("Idle"), "jump": cut("Jump")}
