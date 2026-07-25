# Relatório de Modelagem de Ameaças — STRIDE

*Gerado automaticamente em 2026-07-22T23:31:05 — diagrama analisado: `arquitetura1.png`*

## 1. Componentes identificados no diagrama

| Componente | Instâncias |
|---|---|
| Identidade / Chaves (`auth_identity`) | 2 |
| Cache em memória (`cache`) | 4 |
| Servidor de aplicação / Computação (`compute`) | 5 |
| Banco de dados (`database`) | 2 |
| Gateway de Internet / CDN (`internet_gateway`) | 1 |
| Balanceador de carga (`load_balancer`) | 3 |
| Monitoramento / Auditoria (`monitoring`) | 2 |
| Mensageria / E-mail (`queue_messaging`) | 1 |
| Armazenamento de objetos/arquivos (`storage`) | 6 |
| Usuário / Ator externo (`user`) | 1 |
| WAF / Proteção de borda (`waf_shield`) | 2 |

## 2. Controles compensatórios detectados

- **Denial of Service** parcialmente mitigado por: WAF / Proteção de borda
- **Elevation of Privilege** parcialmente mitigado por: Identidade / Chaves
- **Repudiation** parcialmente mitigado por: Monitoramento / Auditoria
- **Spoofing** parcialmente mitigado por: Identidade / Chaves
- **Tampering** parcialmente mitigado por: WAF / Proteção de borda

## 3. Ameaças por categoria STRIDE

### Spoofing

**Comprometimento do provedor de identidade** — Identidade / Chaves ×2  
Severidade: alta (residual: alta) | CWE: CWE-287

Tokens roubados ou federação mal configurada dão acesso amplo a todos os sistemas integrados.

Contramedidas recomendadas:
- MFA obrigatório + políticas de acesso condicional
- Monitoramento de sign-ins de risco

**Spoofing de remetente (e-mail)** — Mensageria / E-mail  
Severidade: alta → residual: **media** | CWE: CWE-290

Serviços de e-mail sem SPF/DKIM/DMARC permitem falsificação do domínio remetente.

> Risco residual reduzido: controle compensatório presente no diagrama (Identidade / Chaves).

Contramedidas recomendadas:
- Configurar SPF, DKIM e DMARC (p=reject)

**Falsificação de identidade do usuário** — Usuário / Ator externo  
Severidade: alta → residual: **media** | CWE: CWE-287, CWE-290

Um atacante pode se passar por um usuário legítimo usando credenciais roubadas, session hijacking ou phishing.

> Risco residual reduzido: controle compensatório presente no diagrama (Identidade / Chaves).

Contramedidas recomendadas:
- Implementar autenticação multifator (MFA)
- Políticas de senha forte e detecção de credential stuffing
- Tokens de sessão com expiração curta e rotação

**Falsificação de origem (IP spoofing)** — Balanceador de carga ×3  
Severidade: media → residual: **baixa** | CWE: CWE-290

Sem preservação/validação do X-Forwarded-For, backends podem confiar em IPs forjados.

> Risco residual reduzido: controle compensatório presente no diagrama (Identidade / Chaves).

Contramedidas recomendadas:
- Validar cabeçalhos de proxy confiáveis
- Listas de controle na camada de rede (NACL/NSG)

### Tampering

**Adulteração da trilha de auditoria** — Monitoramento / Auditoria ×2  
Severidade: alta (residual: alta) | CWE: CWE-117

Se logs podem ser editados/apagados, toda a capacidade forense é comprometida.

Contramedidas recomendadas:
- Armazenamento imutável (log file validation, WORM)
- Segregação: quem opera o sistema não administra os logs

**Injeção de código e alteração de binários** — Servidor de aplicação / Computação ×5  
Severidade: alta → residual: **media** | CWE: CWE-89, CWE-78

Entradas não validadas (SQLi, command injection) ou binários alterados comprometem a integridade.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Validação/parametrização de todas as entradas
- Integridade de artefatos (assinatura de builds, IMDSv2)

**SQL Injection e alteração não autorizada** — Banco de dados ×2  
Severidade: alta → residual: **media** | CWE: CWE-89

Consultas construídas com concatenação permitem leitura/alteração arbitrária de dados.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Prepared statements/ORM em toda a camada de acesso
- Contas de aplicação com permissões mínimas (sem DDL)

**Manipulação de tráfego em trânsito** — Gateway de Internet / CDN  
Severidade: alta → residual: **media** | CWE: CWE-319

Tráfego entre cliente e borda pode ser interceptado/alterado (MITM) se não houver criptografia fim a fim.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Forçar TLS 1.2+ em todas as conexões (HSTS)
- Certificados gerenciados e renovação automática

**Injeção de mensagens maliciosas** — Mensageria / E-mail  
Severidade: alta → residual: **media** | CWE: CWE-20

Produtores não autenticados podem inserir mensagens forjadas processadas pelos consumidores.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Autorização por fila/tópico e validação de esquema
- Assinatura de mensagens críticas

**Alteração/deleção de objetos** — Armazenamento de objetos/arquivos ×6  
Severidade: alta → residual: **media** | CWE: CWE-284

Sem versionamento e imutabilidade, ransomware ou insider pode destruir dados.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Versionamento + object lock (WORM) para dados críticos
- Backups com retenção imutável

**Bypass de regras do WAF** — WAF / Proteção de borda ×2  
Severidade: media (residual: media) | CWE: CWE-693

Regras desatualizadas ou payloads ofuscados podem contornar a inspeção do WAF.

Contramedidas recomendadas:
- Atualização contínua de regras gerenciadas (OWASP CRS)
- Modo de bloqueio (não apenas detecção) e testes de eficácia periódicos

**Cache poisoning** — Cache em memória ×4  
Severidade: media → residual: **baixa** | CWE: CWE-349

Escrita não autorizada no cache injeta dados falsos servidos a todos os usuários.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Segregar permissões de escrita e validar dados na leitura
- TTLs curtos para dados críticos

### Repudiation

**Logs locais adulteráveis** — Servidor de aplicação / Computação ×5  
Severidade: media → residual: **baixa** | CWE: CWE-778

Logs armazenados apenas na instância podem ser apagados por um invasor.

> Risco residual reduzido: controle compensatório presente no diagrama (Monitoramento / Auditoria).

Contramedidas recomendadas:
- Envio de logs em near-real-time para armazenamento imutável centralizado

**Alterações sem trilha de auditoria** — Banco de dados ×2  
Severidade: media → residual: **baixa** | CWE: CWE-778

Sem audit log no banco, alterações maliciosas não são atribuíveis.

> Risco residual reduzido: controle compensatório presente no diagrama (Monitoramento / Auditoria).

Contramedidas recomendadas:
- Habilitar auditoria nativa do SGBD com retenção adequada

**Mensagens sem rastreabilidade** — Mensageria / E-mail  
Severidade: media → residual: **baixa** | CWE: CWE-778

Sem correlação (trace id) e DLQ, mensagens perdidas/negadas não são auditáveis.

> Risco residual reduzido: controle compensatório presente no diagrama (Monitoramento / Auditoria).

Contramedidas recomendadas:
- Dead-letter queues + correlação distribuída (trace ids)

**Acesso sem registro** — Armazenamento de objetos/arquivos ×6  
Severidade: media → residual: **baixa** | CWE: CWE-778

Sem access logging, não há evidência de quem leu ou alterou objetos.

> Risco residual reduzido: controle compensatório presente no diagrama (Monitoramento / Auditoria).

Contramedidas recomendadas:
- Habilitar access logs/data events para o serviço de auditoria

**Negação de ações realizadas** — Usuário / Ator externo  
Severidade: media → residual: **baixa** | CWE: CWE-778

Usuário nega ter executado uma transação ou ação no sistema por ausência de trilha de auditoria.

> Risco residual reduzido: controle compensatório presente no diagrama (Monitoramento / Auditoria).

Contramedidas recomendadas:
- Logging de auditoria imutável com timestamp e identidade
- Assinatura digital de transações críticas

**Ausência de logs de bloqueio** — WAF / Proteção de borda ×2  
Severidade: baixa (residual: baixa) | CWE: CWE-778

Sem logging das requisições bloqueadas/permitidas, perde-se evidência forense de ataques.

Contramedidas recomendadas:
- Exportar logs do WAF para SIEM/observabilidade central

### Information Disclosure

**Vazamento de segredos e chaves** — Identidade / Chaves ×2  
Severidade: alta (residual: alta) | CWE: CWE-798

Segredos em código, logs ou variáveis expostas comprometem toda a cadeia.

Contramedidas recomendadas:
- Segredos exclusivamente no cofre, nunca em código (ver Aula 06 — Azure Key Vault)
- Varredura de segredos no CI (secret scanning)

**Cache exposto sem autenticação** — Cache em memória ×4  
Severidade: alta (residual: alta) | CWE: CWE-306

Instâncias memcached/Redis abertas permitem leitura de sessões e dados sensíveis em claro.

Contramedidas recomendadas:
- Habilitar autenticação (Redis AUTH/ACL) e TLS
- Cache em sub-rede privada com security groups restritos

**Exposição de segredos no servidor** — Servidor de aplicação / Computação ×5  
Severidade: alta (residual: alta) | CWE: CWE-798

Credenciais hardcoded, variáveis de ambiente ou arquivos de configuração expõem segredos.

Contramedidas recomendadas:
- Cofre de segredos gerenciado (ex.: Key Vault, Secrets Manager)
- Rotação automática de credenciais

**Exfiltração de dados sensíveis** — Banco de dados ×2  
Severidade: alta (residual: alta) | CWE: CWE-311, CWE-200

Acesso não autorizado, backups expostos ou dados sem criptografia levam a vazamento de dados.

Contramedidas recomendadas:
- Criptografia at-rest (KMS/TDE) e in-transit (TLS)
- Banco em sub-rede privada, sem IP público
- Mascaramento/tokenização de dados sensíveis

**Bucket/share público indevido** — Armazenamento de objetos/arquivos ×6  
Severidade: alta (residual: alta) | CWE: CWE-732

Configuração incorreta de ACL expõe arquivos a toda a internet — uma das causas mais comuns de vazamento.

Contramedidas recomendadas:
- Block Public Access no nível da conta
- Varredura contínua de postura (CSPM)
- Criptografia at-rest com chaves gerenciadas

**Exposição de metadados de origem** — Gateway de Internet / CDN  
Severidade: media (residual: media) | CWE: CWE-200

Cabeçalhos mal configurados podem vazar IPs de origem, versões de servidor e topologia interna.

Contramedidas recomendadas:
- Sanitizar cabeçalhos de resposta na borda
- Restringir acesso direto à origem (origin access control)

**Terminação TLS insegura** — Balanceador de carga ×3  
Severidade: media (residual: media) | CWE: CWE-326

Cipher suites fracas ou TLS antigo na terminação expõem o tráfego a downgrade attacks.

Contramedidas recomendadas:
- Política TLS moderna (1.2+/1.3, ciphers fortes)
- Re-criptografia até o backend (end-to-end TLS)

**Dados sensíveis em logs** — Monitoramento / Auditoria ×2  
Severidade: media (residual: media) | CWE: CWE-532

Logs que capturam PII/segredos viram um segundo repositório de dados sensíveis, menos protegido.

Contramedidas recomendadas:
- Sanitização/redação de campos sensíveis antes da ingestão
- RBAC no acesso às ferramentas de observabilidade

### Denial of Service

**Ataques volumétricos na borda** — Gateway de Internet / CDN  
Severidade: alta → residual: **media** | CWE: CWE-400

Ponto de entrada público é alvo natural de DDoS volumétrico e de camada 7.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Proteção DDoS gerenciada (ex.: AWS Shield, Azure DDoS Protection)
- Rate limiting e caching agressivo na CDN

**Esgotamento de conexões** — Balanceador de carga ×3  
Severidade: alta → residual: **media** | CWE: CWE-400

Ataques slowloris/SYN flood podem esgotar o pool de conexões do balanceador.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Timeouts agressivos de conexão ociosa
- Auto scaling do pool de backends e health checks

**Esgotamento de conexões/IOPS** — Banco de dados ×2  
Severidade: media → residual: **baixa** | CWE: CWE-400

Queries pesadas ou flood de conexões degradam o serviço para todos os consumidores.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Connection pooling, réplicas de leitura e limites por usuário

**Flood de mensagens** — Mensageria / E-mail  
Severidade: media → residual: **baixa** | CWE: CWE-400

Produção descontrolada enche filas e atrasa processamento legítimo.

> Risco residual reduzido: controle compensatório presente no diagrama (WAF / Proteção de borda).

Contramedidas recomendadas:
- Cotas por produtor e backpressure nos consumidores

### Elevation of Privilege

**Escalada via permissões de chaves** — Identidade / Chaves ×2  
Severidade: alta (residual: alta) | CWE: CWE-269

Políticas de KMS/Key Vault amplas permitem que um comprometimento decripte tudo.

Contramedidas recomendadas:
- Separação de funções (quem usa ≠ quem administra chaves)
- Rotação automática e RBAC granular

**Execução remota de código e escalada** — Servidor de aplicação / Computação ×5  
Severidade: alta → residual: **media** | CWE: CWE-94, CWE-269

Vulnerabilidades na aplicação ou SO desatualizado permitem RCE e escalada para root/administrador.

> Risco residual reduzido: controle compensatório presente no diagrama (Identidade / Chaves).

Contramedidas recomendadas:
- Patching automatizado de SO e dependências (SCA)
- Princípio do menor privilégio em contas de serviço
- Hardening de imagem base (CIS Benchmarks)

## 4. Sumário executivo

| Severidade residual | Qtde |
|---|---|
| alta | 8 |
| media | 14 |
| baixa | 10 |

| Categoria STRIDE | Qtde |
|---|---|
| Spoofing | 4 |
| Tampering | 8 |
| Repudiation | 6 |
| Information Disclosure | 8 |
| Denial of Service | 4 |
| Elevation of Privilege | 2 |

Foram identificadas **32 ameaças** potenciais, das quais **8 de severidade residual alta**. Recomenda-se priorizar as contramedidas das ameaças de severidade alta antes do deploy em produção.