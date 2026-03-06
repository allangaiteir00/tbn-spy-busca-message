CREATE TABLE IF NOT EXISTS mensagem_indice (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE NOT NULL,
    titulo TEXT NOT NULL,
    data_pregacao TEXT,
    link_upload TEXT,
    mapeado INTEGER DEFAULT 0,
    processado INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS mensagem_conteudo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    indice_id INTEGER NOT NULL,
    paragrafo_ordem INTEGER NOT NULL,
    texto TEXT NOT NULL,
    FOREIGN KEY (indice_id) REFERENCES mensagem_indice (id) ON DELETE CASCADE
);
