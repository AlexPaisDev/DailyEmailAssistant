import os
import sys
import json
import imaplib
import email
from email.header import decode_header
import datetime
from openai import OpenAI

# Search for secrets, get the github token + the list of emails and app passwords in json format
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
CONFIG_EMAILS_JSON = os.environ.get("CONFIG_EMAILS")

if not GITHUB_TOKEN:
    print("Critical Error: Github Token is not configured properly.")
    sys.exit(1)
if not CONFIG_EMAILS_JSON:
    print("Critical Error: Email list is not configured properly.")
  sys.exit(1)

try:
    # Decode Json List to Python Dictionare.
    CONTAS_EMAIL = json.loads(CONFIG_EMAILS_JSON)
except Exception as e:
    print(f"Error reading CONFIG_EMAILS: {e}")
    sys.exit(1)

SERVIDORES_IMAP = {
    "gmail.com": "://gmail.com",
    "outlook.com": "://office365.com",
    "hotmail.com": "://office365.com"
}

def obter_servidor_imap(email_address):
    dominio = email_address.split("@")[-1].lower()
    return SERVIDORES_IMAP.get(dominio, "imap." + dominio)

def obter_emails_de_conta(email_acc, email_pass):
    imap_server = obter_servidor_imap(email_acc)
    # Mask email on github actions console for privacy
    email_mascarado = email_acc.split("@")[0][:3] + "***@" + email_acc.split("@")[-1]
    print(f"A ligar a {email_mascarado} via {imap_server}...")
    
    try:
        mail = imaplib.IMAP4_SSL(imap_server)
        mail.login(email_acc, email_pass)
        mail.select("inbox")
        
        hoje = datetime.date.today().strftime("%d-%b-%Y")
        status, data = mail.search(None, f'(SINCE "{hoje}")')
        
        corpos_email = []
        for num in data.split():
            status, data_email = mail.fetch(num, '(RFC822)')
            msg = email.message_from_bytes(data_email)
            
            assunto = decode_header(msg["Subject"])
            if isinstance(assunto, bytes):
                assunto = assunto.decode(errors="ignore")
                
            corpo = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        corpo = part.get_payload(decode=True).decode(errors="ignore")
                        break
            else:
                corpo = msg.get_payload(decode=True).decode(errors="ignore")
                
            corpos_email.append(f"Conta: {email_mascarado} | Assunto: {assunto}\nConteúdo: {corpo[:400]}\n---")
            
        mail.logout()
        return "\n".join(corpos_email)
    except Exception as e:
        print(f"Erro ao aceder à conta {email_mascarado}: {e}")
        return ""

def gerar_resumo_consolidado(todos_os_emails):
    client = OpenAI(
        base_url="https://githubcopilot.com",
        api_key=GITHUB_TOKEN
    )
    
    resposta = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "És um assistente executivo. Cria um resumo diário conciso dos e-mails em formato de tópicos (bullet points). Categoriza tudo por importância, gerando alertas criticos, fala comigo da forma normal sendo que sou um active gamer e um estudante de eng. informática, está totalmente a vontade para utilizar palavrado atual e de cultura de internet/memes"},
            {"role": "user", "content": todos_os_emails}
        ]
    )
    return resposta.choices.message.content

if __name__ == "__main__":
    compilado_emails = []
    
    for conta, password in CONTAS_EMAIL.items():
        dados_da_conta = obter_emails_de_conta(conta, password)
        if dados_da_conta:
            compilado_emails.append(dados_da_conta)
            
    texto_final_emails = "\n".join(compilado_emails)
    
    if texto_final_emails.strip():
        print("A gerar o resumo consolidado com o GitHub Copilot...")
        relatorio = gerar_resumo_consolidado(texto_final_emails)
        print("\n=== RELATÓRIO DIÁRIO CONSOLIDADO DE E-MAILS ===")
        print(relatorio)
    else:
        print("Nenhum e-mail novo encontrado hoje.")
