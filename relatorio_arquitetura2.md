# Relatório de Modelagem de Ameaças — STRIDE

*Gerado automaticamente em 2026-07-24T21:26:34 — diagrama analisado: `arquitetura2.png`*

## 1. Componentes identificados no diagrama

| Componente | Instâncias |
|---|---|
| API Gateway (`api_gateway`) | 1 |
| Identidade / Chaves (`auth_identity`) | 1 |
| Gateway de Internet / CDN (`internet_gateway`) | 1 |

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

### Tampering

**Manipulação de tráfego em trânsito** — Gateway de Internet / CDN  
Severidade: alta (residual: alta) | CWE: CWE-319

Tráfego entre cliente e borda pode ser interceptado/alterado (MITM) se não houver criptografia fim a fim.

Contramedidas recomendadas:
- Forçar TLS 1.2+ em todas as conexões (HSTS)
- Certificados gerenciados e renovação automática

### Information Disclosure

**Vazamento de segredos e chaves** — Identidade / Chaves  
Severidade: alta (residual: alta) | CWE: CWE-798

Segredos em código, logs ou variáveis expostas comprometem toda a cadeia.

Contramedidas recomendadas:
- Segredos exclusivamente no cofre, nunca em código (ver Aula 06 — Azure Key Vault)
- Varredura de segredos no CI (secret scanning)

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
| alta | 5 |
| media | 5 |
| baixa | 0 |

| Categoria STRIDE | Qtde |
|---|---|
| Spoofing | 2 |
| Tampering | 1 |
| Repudiation | 0 |
| Information Disclosure | 3 |
| Denial of Service | 2 |
| Elevation of Privilege | 2 |

Foram identificadas **10 ameaças** potenciais, das quais **5 de severidade residual alta**. Recomenda-se priorizar as contramedidas das ameaças de severidade alta antes do deploy em produção.