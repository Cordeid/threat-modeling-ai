# Relatório de Modelagem de Ameaças — STRIDE

*Gerado automaticamente em 2026-07-22T23:31:17 — diagrama analisado: `arquitetura2.png`*

## 1. Componentes identificados no diagrama

| Componente | Instâncias |
|---|---|
| API Gateway (`api_gateway`) | 1 |
| Identidade / Chaves (`auth_identity`) | 3 |
| Cache em memória (`cache`) | 1 |
| Servidor de aplicação / Computação (`compute`) | 3 |
| Gateway de Internet / CDN (`internet_gateway`) | 1 |
| Monitoramento / Auditoria (`monitoring`) | 1 |
| Mensageria / E-mail (`queue_messaging`) | 1 |

## 2. Controles compensatórios detectados

- **Elevation of Privilege** parcialmente mitigado por: Identidade / Chaves
- **Repudiation** parcialmente mitigado por: Monitoramento / Auditoria
- **Spoofing** parcialmente mitigado por: Identidade / Chaves

## 3. Ameaças por categoria STRIDE

### Spoofing

**Comprometimento do provedor de identidade** — Identidade / Chaves ×3  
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

**Spoofing de remetente (e-mail)** — Mensageria / E-mail  
Severidade: alta → residual: **media** | CWE: CWE-290

Serviços de e-mail sem SPF/DKIM/DMARC permitem falsificação do domínio remetente.

> Risco residual reduzido: controle compensatório presente no diagrama (Identidade / Chaves).

Contramedidas recomendadas:
- Configurar SPF, DKIM e DMARC (p=reject)

### Tampering

**Injeção de código e alteração de binários** — Servidor de aplicação / Computação ×3  
Severidade: alta (residual: alta) | CWE: CWE-89, CWE-78

Entradas não validadas (SQLi, command injection) ou binários alterados comprometem a integridade.

Contramedidas recomendadas:
- Validação/parametrização de todas as entradas
- Integridade de artefatos (assinatura de builds, IMDSv2)

**Manipulação de tráfego em trânsito** — Gateway de Internet / CDN  
Severidade: alta (residual: alta) | CWE: CWE-319

Tráfego entre cliente e borda pode ser interceptado/alterado (MITM) se não houver criptografia fim a fim.

Contramedidas recomendadas:
- Forçar TLS 1.2+ em todas as conexões (HSTS)
- Certificados gerenciados e renovação automática

**Adulteração da trilha de auditoria** — Monitoramento / Auditoria  
Severidade: alta (residual: alta) | CWE: CWE-117

Se logs podem ser editados/apagados, toda a capacidade forense é comprometida.

Contramedidas recomendadas:
- Armazenamento imutável (log file validation, WORM)
- Segregação: quem opera o sistema não administra os logs

**Injeção de mensagens maliciosas** — Mensageria / E-mail  
Severidade: alta (residual: alta) | CWE: CWE-20

Produtores não autenticados podem inserir mensagens forjadas processadas pelos consumidores.

Contramedidas recomendadas:
- Autorização por fila/tópico e validação de esquema
- Assinatura de mensagens críticas

**Cache poisoning** — Cache em memória  
Severidade: media (residual: media) | CWE: CWE-349

Escrita não autorizada no cache injeta dados falsos servidos a todos os usuários.

Contramedidas recomendadas:
- Segregar permissões de escrita e validar dados na leitura
- TTLs curtos para dados críticos

### Repudiation

**Logs locais adulteráveis** — Servidor de aplicação / Computação ×3  
Severidade: media → residual: **baixa** | CWE: CWE-778

Logs armazenados apenas na instância podem ser apagados por um invasor.

> Risco residual reduzido: controle compensatório presente no diagrama (Monitoramento / Auditoria).

Contramedidas recomendadas:
- Envio de logs em near-real-time para armazenamento imutável centralizado

**Mensagens sem rastreabilidade** — Mensageria / E-mail  
Severidade: media → residual: **baixa** | CWE: CWE-778

Sem correlação (trace id) e DLQ, mensagens perdidas/negadas não são auditáveis.

> Risco residual reduzido: controle compensatório presente no diagrama (Monitoramento / Auditoria).

Contramedidas recomendadas:
- Dead-letter queues + correlação distribuída (trace ids)

### Information Disclosure

**Vazamento de segredos e chaves** — Identidade / Chaves ×3  
Severidade: alta (residual: alta) | CWE: CWE-798

Segredos em código, logs ou variáveis expostas comprometem toda a cadeia.

Contramedidas recomendadas:
- Segredos exclusivamente no cofre, nunca em código (ver Aula 06 — Azure Key Vault)
- Varredura de segredos no CI (secret scanning)

**Cache exposto sem autenticação** — Cache em memória  
Severidade: alta (residual: alta) | CWE: CWE-306

Instâncias memcached/Redis abertas permitem leitura de sessões e dados sensíveis em claro.

Contramedidas recomendadas:
- Habilitar autenticação (Redis AUTH/ACL) e TLS
- Cache em sub-rede privada com security groups restritos

**Exposição de segredos no servidor** — Servidor de aplicação / Computação ×3  
Severidade: alta (residual: alta) | CWE: CWE-798

Credenciais hardcoded, variáveis de ambiente ou arquivos de configuração expõem segredos.

Contramedidas recomendadas:
- Cofre de segredos gerenciado (ex.: Key Vault, Secrets Manager)
- Rotação automática de credenciais

**Vazamento de erros internos** — API Gateway  
Severidade: media (residual: media) | CWE: CWE-209

Mensagens de erro detalhadas dos backends propagadas ao cliente expõem stack traces e estrutura interna.

Contramedidas recomendadas:
- Padronizar respostas de erro no gateway (error mapping)

**Exposição de metadados de origem** — Gateway de Internet / CDN  
Severidade: media (residual: media) | CWE: CWE-200

Cabeçalhos mal configurados podem vazar IPs de origem, versões de servidor e topologia interna.

Contramedidas recomendadas:
- Sanitizar cabeçalhos de resposta na borda
- Restringir acesso direto à origem (origin access control)

**Dados sensíveis em logs** — Monitoramento / Auditoria  
Severidade: media (residual: media) | CWE: CWE-532

Logs que capturam PII/segredos viram um segundo repositório de dados sensíveis, menos protegido.

Contramedidas recomendadas:
- Sanitização/redação de campos sensíveis antes da ingestão
- RBAC no acesso às ferramentas de observabilidade

### Denial of Service

**Ataques volumétricos na borda** — Gateway de Internet / CDN  
Severidade: alta (residual: alta) | CWE: CWE-400

Ponto de entrada público é alvo natural de DDoS volumétrico e de camada 7.

Contramedidas recomendadas:
- Proteção DDoS gerenciada (ex.: AWS Shield, Azure DDoS Protection)
- Rate limiting e caching agressivo na CDN

**Abuso de cota e flood de requisições** — API Gateway  
Severidade: media (residual: media) | CWE: CWE-770

Sem throttling, um cliente pode esgotar recursos dos backends.

Contramedidas recomendadas:
- Rate limiting e cotas por chave de API/cliente
- Validação e limite de tamanho de payload

**Flood de mensagens** — Mensageria / E-mail  
Severidade: media (residual: media) | CWE: CWE-400

Produção descontrolada enche filas e atrasa processamento legítimo.

Contramedidas recomendadas:
- Cotas por produtor e backpressure nos consumidores

### Elevation of Privilege

**Escalada via permissões de chaves** — Identidade / Chaves ×3  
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

**Execução remota de código e escalada** — Servidor de aplicação / Computação ×3  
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
| alta | 10 |
| media | 10 |
| baixa | 2 |

| Categoria STRIDE | Qtde |
|---|---|
| Spoofing | 3 |
| Tampering | 5 |
| Repudiation | 2 |
| Information Disclosure | 6 |
| Denial of Service | 3 |
| Elevation of Privilege | 3 |

Foram identificadas **22 ameaças** potenciais, das quais **10 de severidade residual alta**. Recomenda-se priorizar as contramedidas das ameaças de severidade alta antes do deploy em produção.