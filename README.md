# Service Desk — Full Stack Management System

Sistema demonstrativo de gestão de chamados: painel responsivo, API REST, banco relacional, autenticação e permissões.

![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white) ![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black) ![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white) [![CI](https://github.com/eniohenrique/full-stack-management-system/actions/workflows/ci.yml/badge.svg)](https://github.com/eniohenrique/full-stack-management-system/actions/workflows/ci.yml)


## Demonstração online | Live demo

[**Acessar demonstração interativa**](https://enio-henrique-portfolio.enio-henrique12.chatgpt.site/demo.html?project=desk) · [Portfólio profissional](https://enio-henrique-portfolio.enio-henrique12.chatgpt.site)

A demo permite criar, filtrar, alterar status e excluir chamados de exemplo, com indicadores e dois perfis. Os dados ficam em memória e a troca de perfil simula permissões; não é autenticação real. A API FastAPI, autenticação e SQLite do projeto original são executados localmente.

![Screenshot real da demonstração web](docs/demo.jpg)

### Arquitetura da versão web

```mermaid
flowchart LR
 A[Interface Service Desk] --> B{Perfil de demonstração}
 B -->|Administrador| C[CRUD de chamados]
 B -->|Visualizador| D[Somente leitura]
 C --> E[Estado em memória]
 D --> E
 E --> F[Dashboard e filtros]
```

A arquitetura original do laboratório está documentada abaixo.

## Funcionalidades
- Login e logout; sessão de uma hora, token aleatório armazenado com hash.
- Senhas protegidas com PBKDF2, salt independente e comparação constante.
- Perfis administrador (criação, alteração de status, exclusão) e visualizador (leitura).
- Painel de indicadores, filtro de status, prioridades e layout adaptável.
- Validação de dados no servidor, consultas SQL parametrizadas e API OpenAPI.
- Testes automatizados de autorização, sessão, ciclo de chamados e interface servida.

```mermaid
flowchart LR
  A[Interface HTML CSS JS] -->|REST + token| B[FastAPI]
  B --> C[Autenticação e autorização]
  C --> D[(SQLite)]
```

## Execução local
```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
Configure senhas locais distintas com pelo menos 12 caracteres nas variáveis de ambiente ADMIN_PASSWORD e VIEWER_PASSWORD. Não coloque senhas no Git. Depois:
```bash
python -m uvicorn app:create_app --factory --host 127.0.0.1 --port 8000
```
Acesse http://127.0.0.1:8000 e use o usuário admin ou viewer com a senha configurada. Usuários são criados somente se não existirem. A documentação REST está em /docs. O banco tickets.db não deve ser versionado.

## Testes
```bash
python -m unittest -v
node --check static/app.js
```
Cinco testes automatizados da API passaram localmente (incluindo entrega do HTML). A sintaxe JavaScript foi validada; não foi realizado teste visual em navegador. Esta primeira versão utiliza FastAPI, JavaScript sem framework e SQLite, para manter o laboratório pequeno e executável. React, Spring Boot e PostgreSQL são possibilidades de evolução.

## Limites
Ambiente demonstrativo local. Antes de disponibilizar na internet, implementar TLS, limitação de tentativas de login, auditoria das alterações, política de senhas, expiração/rotação/gestão de sessões e revisão de segurança. Não inserir informações reais de clientes.

## English
An independent service-desk management lab with a responsive dashboard, REST API, role-based authorization, SQLite persistence and automated API tests.
