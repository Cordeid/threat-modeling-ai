# Relatório de Modelagem de Ameaças — STRIDE

*Gerado automaticamente em 2026-07-22T23:27:23 — diagrama analisado: `arquitetura2.png`*

## 1. Componentes identificados no diagrama

| Componente | Instâncias |
|---|---|
| API Gateway (`api_gateway`) | 1 |
| Identidade / Chaves (`auth_identity`) | 2 |
| Cache em memória (`cache`) | 1 |
| Servidor de aplicação / Computação (`compute`) | 3 |
| Gateway de Internet / CDN (`internet_gateway`) | 1 |
| Monitoramento / Auditoria (`monitoring`) | 1 |

## 2. Controles compensatórios detectados

- **Elevation of Privilege** parcialmente mitigado por: Identidade / Chaves
- **Repudiation** parcialmente mitigado por: Monitoramento / Auditoria
- **Spoofing** parcialmente mitigado por: Identidade / Chaves

## 3. Ameaças por categoria STRIDE

### Spoofing

**Comprometimento do provedor de identidade** — Identidade / Chaves ×2  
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

### Information Disclosure

**Vazamento de segredos e chaves** — Identidade / Chaves ×2  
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

### Elevation of Privilege

**Escalada via permissões de chaves** — Identidade / Chaves ×2  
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
| alta | 9 |
| media | 8 |
| baixa | 1 |

| Categoria STRIDE | Qtde |
|---|---|
| Spoofing | 2 |
| Tampering | 4 |
| Repudiation | 1 |
| Information Disclosure | 6 |
| Denial of Service | 2 |
| Elevation of Privilege | 3 |

Foram identificadas **18 ameaças** potenciais, das quais **9 de severidade residual alta**. Recomenda-se priorizar as contramedidas das ameaças de severidade alta antes do deploy em produção.