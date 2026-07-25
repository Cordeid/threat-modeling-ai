# Relatório de Modelagem de Ameaças — STRIDE

*Gerado automaticamente em 2026-07-23T21:08:34 — diagrama analisado: `arquitetura2.png`*

## 1. Componentes identificados no diagrama

| Componente | Instâncias |
|---|---|
| API Gateway (`api_gateway`) | 1 |
| Identidade / Chaves (`auth_identity`) | 3 |
| Servidor de aplicação / Computação (`compute`) | 1 |
| Monitoramento / Auditoria (`monitoring`) | 2 |
| Armazenamento de objetos/arquivos (`storage`) | 1 |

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

### Tampering

**Injeção de código e alteração de binários** — Servidor de aplicação / Computação  
Severidade: alta (residual: alta) | CWE: CWE-89, CWE-78

Entradas não validadas (SQLi, command injection) ou binários alterados comprometem a integridade.

Contramedidas recomendadas:
- Validação/parametrização de todas as entradas
- Integridade de artefatos (assinatura de builds, IMDSv2)

**Adulteração da trilha de auditoria** — Monitoramento / Auditoria ×2  
Severidade: alta (residual: alta) | CWE: CWE-117

Se logs podem ser editados/apagados, toda a capacidade forense é comprometida.

Contramedidas recomendadas:
- Armazenamento imutável (log file validation, WORM)
- Segregação: quem opera o sistema não administra os logs

**Alteração/deleção de objetos** — Armazenamento de objetos/arquivos  
Severidade: alta (residual: alta) | CWE: CWE-284

Sem versionamento e imutabilidade, ransomware ou insider pode destruir dados.

Contramedidas recomendadas:
- Versionamento + object lock (WORM) para dados críticos
- Backups com retenção imutável

### Repudiation

**Logs locais adulteráveis** — Servidor de aplicação / Computação  
Severidade: media → residual: **baixa** | CWE: CWE-778

Logs armazenados apenas na instância podem ser apagados por um invasor.

> Risco residual reduzido: controle compensatório presente no diagrama (Monitoramento / Auditoria).

Contramedidas recomendadas:
- Envio de logs em near-real-time para armazenamento imutável centralizado

**Acesso sem registro** — Armazenamento de objetos/arquivos  
Severidade: media → residual: **baixa** | CWE: CWE-778

Sem access logging, não há evidência de quem leu ou alterou objetos.

> Risco residual reduzido: controle compensatório presente no diagrama (Monitoramento / Auditoria).

Contramedidas recomendadas:
- Habilitar access logs/data events para o serviço de auditoria

### Information Disclosure

**Vazamento de segredos e chaves** — Identidade / Chaves ×3  
Severidade: alta (residual: alta) | CWE: CWE-798

Segredos em código, logs ou variáveis expostas comprometem toda a cadeia.

Contramedidas recomendadas:
- Segredos exclusivamente no cofre, nunca em código (ver Aula 06 — Azure Key Vault)
- Varredura de segredos no CI (secret scanning)

**Exposição de segredos no servidor** — Servidor de aplicação / Computação  
Severidade: alta (residual: alta) | CWE: CWE-798

Credenciais hardcoded, variáveis de ambiente ou arquivos de configuração expõem segredos.

Contramedidas recomendadas:
- Cofre de segredos gerenciado (ex.: Key Vault, Secrets Manager)
- Rotação automática de credenciais

**Bucket/share público indevido** — Armazenamento de objetos/arquivos  
Severidade: alta (residual: alta) | CWE: CWE-732

Configuração incorreta de ACL expõe arquivos a toda a internet — uma das causas mais comuns de vazamento.

Contramedidas recomendadas:
- Block Public Access no nível da conta
- Varredura contínua de postura (CSPM)
- Criptografia at-rest com chaves gerenciadas

**Vazamento de erros internos** — API Gateway  
Severidade: media (residual: media) | CWE: CWE-209

Mensagens de erro detalhadas dos backends propagadas ao cliente expõem stack traces e estrutura interna.

Contramedidas recomendadas:
- Padronizar respostas de erro no gateway (error mapping)

**Dados sensíveis em logs** — Monitoramento / Auditoria ×2  
Severidade: media (residual: media) | CWE: CWE-532

Logs que capturam PII/segredos viram um segundo repositório de dados sensíveis, menos protegido.

Contramedidas recomendadas:
- Sanitização/redação de campos sensíveis antes da ingestão
- RBAC no acesso às ferramentas de observabilidade

### Denial of Service

**Abuso de cota e flood de requisições** — API Gateway  
Severidade: media (residual: media) | CWE: CWE-770

Sem throttling, um cliente pode esgotar recursos dos backends.

Contramedidas recomendadas:
- Rate limiting e cotas por chave de API/cliente
- Validação e limite de tamanho de payload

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

**Execução remota de código e escalada** — Servidor de aplicação / Computação  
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
| media | 6 |
| baixa | 2 |

| Categoria STRIDE | Qtde |
|---|---|
| Spoofing | 2 |
| Tampering | 3 |
| Repudiation | 2 |
| Information Disclosure | 5 |
| Denial of Service | 1 |
| Elevation of Privilege | 3 |

Foram identificadas **16 ameaças** potenciais, das quais **8 de severidade residual alta**. Recomenda-se priorizar as contramedidas das ameaças de severidade alta antes do deploy em produção.