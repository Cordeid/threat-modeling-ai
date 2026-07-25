# Relatório de Modelagem de Ameaças — STRIDE

*Gerado automaticamente em 2026-07-23T21:08:05 — diagrama analisado: `arquitetura2.png`*

## 1. Componentes identificados no diagrama

| Componente | Instâncias |
|---|---|
| API Gateway (`api_gateway`) | 1 |
| Identidade / Chaves (`auth_identity`) | 1 |
| Banco de dados (`database`) | 2 |
| Balanceador de carga (`load_balancer`) | 1 |

## 2. Controles compensatórios detectados

- **Elevation of Privilege** parcialmente mitigado por: Identidade / Chaves
- **Spoofing** parcialmente mitigado por: Identidade / Chaves

## 3. Ameaças por categoria STRIDE

### Spoofing

**Comprometimento do provedor de identidade** — Identidade / Chaves  
Severidade: alta (residual: alta) | CWE: CWE-287

Tokens roubados ou federação mal configurada dão acesso amplo a todos os sistemas integrados.

Contramedidas recomendadas:
- MFA obrigatório + políticas de acesso condicional
- Monitoramento de sign-ins de risco

**Consumo de API sem autenticação forte** — API Gateway  
Severidade: alta → residual: **media** | CWE: CWE-306

APIs expostas sem validação de identidade permitem que atacantes se passem por clientes legítimos.

> Risco residual reduzido: controle compensatório presente no diagrama (Identidade / Chaves).

Contramedidas recomendadas:
- OAuth 2.0 / OpenID Connect com validação de tokens JWT
- mTLS para APIs de alto risco

**Falsificação de origem (IP spoofing)** — Balanceador de carga  
Severidade: media → residual: **baixa** | CWE: CWE-290

Sem preservação/validação do X-Forwarded-For, backends podem confiar em IPs forjados.

> Risco residual reduzido: controle compensatório presente no diagrama (Identidade / Chaves).

Contramedidas recomendadas:
- Validar cabeçalhos de proxy confiáveis
- Listas de controle na camada de rede (NACL/NSG)

### Tampering

**SQL Injection e alteração não autorizada** — Banco de dados ×2  
Severidade: alta (residual: alta) | CWE: CWE-89

Consultas construídas com concatenação permitem leitura/alteração arbitrária de dados.

Contramedidas recomendadas:
- Prepared statements/ORM em toda a camada de acesso
- Contas de aplicação com permissões mínimas (sem DDL)

### Repudiation

**Alterações sem trilha de auditoria** — Banco de dados ×2  
Severidade: media (residual: media) | CWE: CWE-778

Sem audit log no banco, alterações maliciosas não são atribuíveis.

Contramedidas recomendadas:
- Habilitar auditoria nativa do SGBD com retenção adequada

### Information Disclosure

**Vazamento de segredos e chaves** — Identidade / Chaves  
Severidade: alta (residual: alta) | CWE: CWE-798

Segredos em código, logs ou variáveis expostas comprometem toda a cadeia.

Contramedidas recomendadas:
- Segredos exclusivamente no cofre, nunca em código (ver Aula 06 — Azure Key Vault)
- Varredura de segredos no CI (secret scanning)

**Exfiltração de dados sensíveis** — Banco de dados ×2  
Severidade: alta (residual: alta) | CWE: CWE-311, CWE-200

Acesso não autorizado, backups expostos ou dados sem criptografia levam a vazamento de dados.

Contramedidas recomendadas:
- Criptografia at-rest (KMS/TDE) e in-transit (TLS)
- Banco em sub-rede privada, sem IP público
- Mascaramento/tokenização de dados sensíveis

**Vazamento de erros internos** — API Gateway  
Severidade: media (residual: media) | CWE: CWE-209

Mensagens de erro detalhadas dos backends propagadas ao cliente expõem stack traces e estrutura interna.

Contramedidas recomendadas:
- Padronizar respostas de erro no gateway (error mapping)

**Terminação TLS insegura** — Balanceador de carga  
Severidade: media (residual: media) | CWE: CWE-326

Cipher suites fracas ou TLS antigo na terminação expõem o tráfego a downgrade attacks.

Contramedidas recomendadas:
- Política TLS moderna (1.2+/1.3, ciphers fortes)
- Re-criptografia até o backend (end-to-end TLS)

### Denial of Service

**Esgotamento de conexões** — Balanceador de carga  
Severidade: alta (residual: alta) | CWE: CWE-400

Ataques slowloris/SYN flood podem esgotar o pool de conexões do balanceador.

Contramedidas recomendadas:
- Timeouts agressivos de conexão ociosa
- Auto scaling do pool de backends e health checks

**Abuso de cota e flood de requisições** — API Gateway  
Severidade: media (residual: media) | CWE: CWE-770

Sem throttling, um cliente pode esgotar recursos dos backends.

Contramedidas recomendadas:
- Rate limiting e cotas por chave de API/cliente
- Validação e limite de tamanho de payload

**Esgotamento de conexões/IOPS** — Banco de dados ×2  
Severidade: media (residual: media) | CWE: CWE-400

Queries pesadas ou flood de conexões degradam o serviço para todos os consumidores.

Contramedidas recomendadas:
- Connection pooling, réplicas de leitura e limites por usuário

### Elevation of Privilege

**Escalada via permissões de chaves** — Identidade / Chaves  
Severidade: alta (residual: alta) | CWE: CWE-269

Políticas de KMS/Key Vault amplas permitem que um comprometimento decripte tudo.

Contramedidas recomendadas:
- Separação de funções (quem usa ≠ quem administra chaves)
- Rotação automática e RBAC granular

**Broken Object Level Authorization (BOLA)** — API Gateway  
Severidade: alta → residual: **media** | CWE: CWE-639

Falhas de autorização por objeto permitem acessar recursos de outros usuários (OWASP API #1).

> Risco residual reduzido: controle compensatório presente no diagrama (Identidade / Chaves).

Contramedidas recomendadas:
- Autorização por recurso no gateway e no backend (defense in depth)
- Testes automatizados de autorização por endpoint

## 4. Sumário executivo

| Severidade residual | Qtde |
|---|---|
| alta | 6 |
| media | 7 |
| baixa | 1 |

| Categoria STRIDE | Qtde |
|---|---|
| Spoofing | 3 |
| Tampering | 1 |
| Repudiation | 1 |
| Information Disclosure | 4 |
| Denial of Service | 3 |
| Elevation of Privilege | 2 |

Foram identificadas **14 ameaças** potenciais, das quais **6 de severidade residual alta**. Recomenda-se priorizar as contramedidas das ameaças de severidade alta antes do deploy em produção.