# Sistema de Consulta de Horários Escolares

Protótipo do Projeto Integrador III-A (Análise e Desenvolvimento de Sistemas).

Permite consultar horários por **turma** ou por **professor**, com interface gráfica em **Tkinter**, servidor **HTTPS** e horários armazenados em arquivo **JSON**. Nenhum banco de dados ou hospedagem é necessário.

> **ATENÇÃO:** Horários transcritos do PDF vespertino enviado. Confirme a autorização e a vigência antes de divulgar. O nome do arquivo indica 12/08/2026, mas o rodapé indica 11/08/2025. A aula 6 das turmas técnicas consta como 13:00–13:45, sobrepondo-se à primeira aula; o horário foi preservado. A quinta aula consta como 16:50–17:30. Siglas ambíguas foram mantidas. Não armazene dados pessoais sensíveis.

## Requisitos

- Computador com Python 3.10 ou superior.
- Tkinter habilitado (normalmente incluído no Python para Windows; em algumas distribuições Linux instale o pacote `python3-tk`).
- Dependência Python `cryptography`, instalada conforme abaixo.

## Executar (Windows, Linux ou macOS)

1. Extraia todos os arquivos do ZIP na mesma pasta.
2. Abra um terminal dentro da pasta do projeto.
3. Instale a dependência:

   ```bash
   python -m pip install -r requirements.txt
   ```

   No Windows, se `python` não funcionar, experimente `py`; no Linux/macOS pode ser `python3`.
4. Inicie o servidor no terminal 1:

   ```bash
   python servidor.py
   ```

   Na primeira execução, serão criados automaticamente um certificado TLS e uma chave privada de **uso local** na pasta `certificados/`. Mantenha o servidor aberto.
5. Em outro terminal, na mesma pasta, inicie a interface:

   ```bash
   python cliente.py
   ```

6. Na aba **Consultar por turma**, selecione a turma e o dia e clique em **Consultar horários**. Repita na aba **Consultar por professor**.
7. Para encerrar, feche a interface e pressione `Ctrl+C` no terminal do servidor.

## Arquitetura e segurança

```text
Cliente (Tkinter) -- HTTPS/TLS --> Servidor Python (HTTPServer + SSL)
       tela           requisição        |       resposta JSON
                                       v
                              dados/horarios.json
```

- O cliente consulta endpoints como `/api/turmas`, `/api/professores`, `/api/horarios/turma?nome=...` e `/api/horarios/professor?nome=...`.
- O servidor lê o JSON e responde com os dados correspondentes.
- A comunicação é criptografada por TLS (mínimo 1.2), usando certificado autoassinado gerado localmente. O cliente confia **apenas** no certificado criado para este protótipo, por meio do arquivo `certificados/certificado-local.pem`.
- A chave privada fica apenas no computador que executa o servidor. **Não publique nem compartilhe** a pasta `certificados`, especialmente o arquivo `chave-local.pem`.
- Este protótipo foi projetado para **demonstração local no mesmo computador**, não para implantação pública. Não desabilite a validação de certificado. Se apagar os certificados, reinicie o servidor para criar novos antes de abrir o cliente.
- Sem autenticação: consulte somente horários e nomes de professores cuja divulgação foi autorizada. Para produção, seriam necessários controles adicionais.

## Alterar os horários

Edite `dados/horarios.json` em um editor de texto. Cada aula contém:

```json
{
  "dia": "Segunda-feira",
  "inicio": "07:00",
  "fim": "07:50",
  "turma": "1º A",
  "disciplina": "Português",
  "professor": "Ana Lima"
}
```

Altere também `escola` (nome real autorizado). Salve como UTF-8 e clique em **Consultar horários** novamente. O servidor relê o arquivo a cada solicitação. Feche e abra o cliente para atualizar as listas de turmas e professores.

## Validação e entregas acadêmicas

1. Converse com representante da instituição sobre a necessidade de consulta de horários e confirme quais informações podem ser mostradas.
2. Personalize os dados aprovados e demonstre consultas por turma e professor.
3. Registre capturas de tela e as considerações reais do representante (sem inventar aprovação).
4. Grave vídeo de até 10 minutos mostrando a interface, as duas consultas e a comunicação cliente-servidor (inclua uma imagem dos dois terminais, se desejar).
5. Prepare relatório técnico de até cinco páginas (sem contar capa e referências) e documentos extensionistas assinados, conforme orientações do professor.

## Resolução de problemas

- **Certificado não encontrado**: inicie `servidor.py` antes de `cliente.py`.
- **Não foi possível conectar**: mantenha servidor aberto e confira a porta 8443.
- **Falha ao carregar os horários**: verifique a sintaxe JSON em `dados/horarios.json`.
- **Erro de Tkinter**: use Python com suporte à interface gráfica; não execute em ambiente sem tela.
- **Porta já em uso**: feche outra instância do servidor.
