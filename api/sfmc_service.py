#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Salesforce Marketing Cloud Integration Service
===============================================
Serviço para enviar HTMLs gerados para o Content Builder do SFMC via API REST.

Autor: Agente de Integração SFMC
Data: 2026

CONFIGURAÇÃO DO .env:
---------------------
Crie um arquivo .env na raiz do projeto com as seguintes variáveis:

    SFMC_AUTH_URL=https://YOUR_SUBDOMAIN.auth.marketingcloudapis.com
    SFMC_CLIENT_ID=your_client_id_here
    SFMC_CLIENT_SECRET=your_client_secret_here
    SFMC_ACCOUNT_ID=your_account_id_here

Para obter essas credenciais:
1. Acesse Setup > Apps > Installed Packages no Marketing Cloud
2. Crie ou edite um Installed Package com Server-to-Server integration
3. Copie as credenciais geradas
"""

import os
import re
import json
import time
from html import unescape
import logging
from typing import Dict, Optional, Any
from datetime import datetime

import requests
from dotenv import load_dotenv

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)
# ============================================================================
# TEMPLATE PREVIEW SMS (Exigido pelo Content Builder)
# ============================================================================
_SMS_HTML_PREVIEW_TEMPLATE = """<!doctype html>
<html>
<head>
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<style>
	html, body { margin: 0; padding: 0; height: 100%; width: 100%; font-family: sans-serif; background-color: #ECEBEA; line-height: 1.4; }
	.sms-previewer { width: inherit; height: inherit; position: relative; }
	header { height: 45px; background-color: #16325C; text-align: center; color: #fff; padding: 12px 8px 8px; }
	.user-icon { width: 22px; height: 22px; margin: 0 auto 4px; background: url('https://image.s8.exacttarget.com/lib/fe8e1c72746d057a70/m/1/bdf53405-b91f-461f-b82c-d4d8fbe46097.png'); }
	.from-name { font-size: 12px; }
	.sms-content-container { padding: 24px 12px; }
	.text-bubble { position: relative; padding: 12px; background: white; border-radius: 10px; color: black; display: block; font-size: 14px; max-width: 214px; margin: 0px 54px 8px 7px; word-break: break-word; white-space: pre-wrap; }
	.text-bubble:before { content: ""; position: absolute; z-index: 2; bottom: -2px; left: -7px; height: 20px; border-left: 20px solid white; border-bottom-right-radius: 16px 14px; transform: translate(0, -2px); }
	.text-bubble:after { content: ""; position: absolute; z-index: 3; bottom: -2px; left: 4px; width: 26px; height: 20px; background: #ecebea; border-bottom-right-radius: 10px; transform: translate(-30px, -2px); }
	.clearfix:after { visibility: hidden; display: block; content: ""; clear: both; height: 0; }
	</style>
</head>
<body>
	<div class="sms-previewer">
		<header><div class="user-icon"></div><div class="from-name">FGV</div></header>
		<div class="sms-content-container clearfix">
			<div class="text-bubble"><span>{sms_text}</span></div>
		</div>
	</div>
</body>
</html>"""


class SalesforceMarketingCloudService:
    """
    Serviço de integração com o Salesforce Marketing Cloud.
    
    Funcionalidades:
    - Autenticação OAuth 2.0 (client_credentials)
    - Cache de token com validação de expiração
    - Upload de HTMLs para o Content Builder
    - Criação de pastas (categories) no Content Builder
    - Suporte a atributos customizados de email
    - Tratamento correto de AMPScript
    - Retry automático em caso de token expirado
    
    Exemplo de uso:
    --------------
    ```python
    from sfmc_service import SalesforceMarketingCloudService
    
    sfmc = SalesforceMarketingCloudService()
    
    # Criar pasta e fazer upload
    folder_id = sfmc.get_or_create_folder("HTML_INSCRICAO")
    
    resultado = sfmc.upload_html(
        nome="Email Marketing - Campanha Janeiro",
        html_content="<html>...</html>",
        folder_id=folder_id,
        attributes={"Parâmetro 1": "valor1", "Parâmetro 2": "valor2"}
    )
    
    if resultado["success"]:
        print(f"Asset criado: {resultado['asset_id']}")
    else:
        print(f"Erro: {resultado['error']}")
    ```
    """
    
    # Constantes
    ASSET_TYPE_HTML_EMAIL = 208
    ASSET_TYPE_NAME = "htmlemail"
    ASSET_TYPE_SMS_MESSAGE = 230
    ASSET_TYPE_SMS_NAME = "jsonmessage"
    TOKEN_EXPIRY_MARGIN_SECONDS = 60  # Renovar token 60s antes de expirar
    
    # ID da pasta raiz do Content Builder (geralmente 0 ou específico da BU)
    CONTENT_BUILDER_ROOT_CATEGORY_ID = 0
    
    def __init__(self, env_path: Optional[str] = None):
        """
        Inicializa o serviço carregando as credenciais do arquivo .env.
        
        Args:
            env_path: Caminho opcional para o arquivo .env. 
                      Se não fornecido, busca na raiz do projeto.
        """
        # Carregar variáveis de ambiente
        if env_path:
            load_dotenv(env_path)
        else:
            load_dotenv()
        
        # Carregar configurações
        self.auth_url = os.getenv('SFMC_AUTH_URL')
        self.client_id = os.getenv('SFMC_CLIENT_ID')
        self.client_secret = os.getenv('SFMC_CLIENT_SECRET')
        self.account_id = os.getenv('SFMC_ACCOUNT_ID')
        
        # Validar configurações obrigatórias
        self._validate_config()
        
        # Cache do token
        self._access_token: Optional[str] = None
        self._token_expiry: Optional[float] = None
        self._rest_instance_url: Optional[str] = None
        
        # Cache de pastas criadas (nome -> id)
        self._folder_cache: Dict[str, int] = {}
        
        logger.info("SalesforceMarketingCloudService inicializado com sucesso")
    
    def _validate_config(self) -> None:
        """Valida se todas as configurações obrigatórias estão presentes."""
        missing = []
        
        if not self.auth_url:
            missing.append('SFMC_AUTH_URL')
        if not self.client_id:
            missing.append('SFMC_CLIENT_ID')
        if not self.client_secret:
            missing.append('SFMC_CLIENT_SECRET')
        if not self.account_id:
            missing.append('SFMC_ACCOUNT_ID')
        
        if missing:
            error_msg = (
                f"Variáveis de ambiente ausentes: {', '.join(missing)}. "
                "Configure o arquivo .env com as credenciais do SFMC."
            )
            logger.error(error_msg)
            raise ValueError(error_msg)
    
    def _is_token_valid(self) -> bool:
        """
        Verifica se o token atual ainda é válido.
        
        Considera uma margem de segurança para evitar que o token expire
        durante uma requisição.
        """
        if not self._access_token or not self._token_expiry:
            return False
        
        # Token é válido se ainda tiver tempo restante (com margem de segurança)
        current_time = time.time()
        return current_time < (self._token_expiry - self.TOKEN_EXPIRY_MARGIN_SECONDS)
    
    def _authenticate(self, force_refresh: bool = False) -> bool:
        """
        Realiza autenticação OAuth 2.0 com o SFMC.
        
        Args:
            force_refresh: Se True, força renovação mesmo com token válido.
            
        Returns:
            True se autenticação foi bem sucedida, False caso contrário.
        """
        # Usar token em cache se ainda válido
        if not force_refresh and self._is_token_valid():
            logger.debug("Usando token em cache (ainda válido)")
            return True
        
        logger.info("Realizando autenticação OAuth 2.0 com SFMC...")
        
        auth_endpoint = f"{self.auth_url.rstrip('/')}/v2/token"
        
        payload = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "account_id": self.account_id
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.post(
                auth_endpoint,
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                self._access_token = data.get('access_token')
                expires_in = data.get('expires_in', 1200)  # Default 20 min
                self._token_expiry = time.time() + expires_in
                self._rest_instance_url = data.get('rest_instance_url')
                
                # Log seguro (não expõe o token)
                expiry_datetime = datetime.fromtimestamp(self._token_expiry)
                logger.info(
                    f"Autenticação bem sucedida. "
                    f"Token expira em: {expiry_datetime.strftime('%H:%M:%S')} "
                    f"REST URL: {self._rest_instance_url}"
                )
                return True
            else:
                logger.error(
                    f"Falha na autenticação. Status: {response.status_code}. "
                    f"Resposta: {response.text}"
                )
                return False
                
        except requests.exceptions.Timeout:
            logger.error("Timeout na autenticação com SFMC")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"Erro de conexão na autenticação: {e}")
            return False
        except json.JSONDecodeError as e:
            logger.error(f"Erro ao decodificar resposta de autenticação: {e}")
            return False
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Retorna os headers de autenticação para requisições à API."""
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json"
        }
    
    def _update_email_attributes(
        self,
        asset_id: int,
        attributes: Dict[str, str]
    ) -> bool:
        """
        Atualiza os atributos de email (__AdditionalEmailAttribute1-5) após criação.
        
        Args:
            asset_id: ID do asset criado
            attributes: Dicionário com atributos a atualizar
            
        Returns:
            True se atualização foi bem sucedida, False caso contrário
        """
        try:
            atributos_preenchidos = {k: v for k, v in attributes.items() if v}
            if not atributos_preenchidos:
                return False
            
            # Mapear nomes amigáveis para nomes técnicos
            attribute_mapping = {
                "Parâmetro 1": "__AdditionalEmailAttribute1",
                "Parâmetro 2": "__AdditionalEmailAttribute2",
                "Parâmetro 3": "__AdditionalEmailAttribute3",
                "Parâmetro 4": "__AdditionalEmailAttribute4",
                "Parâmetro 5": "__AdditionalEmailAttribute5",
            }
            
            # Construir lista de atributos no formato correto da API
            attributes_list = []
            for key, value in atributos_preenchidos.items():
                attr_name = attribute_mapping.get(key, key)
                attributes_list.append({
                    "name": attr_name,
                    "value": str(value),
                    "attributeType": "text",
                    "channel": "email"
                })
            
            # Construir payload de atualização com estrutura correta
            update_payload = {
                "data": {
                    "email": {
                        "attributes": attributes_list
                    }
                }
            }
            
            # Endpoint de atualização
            endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/assets/{asset_id}"
            
            response = requests.patch(
                endpoint,
                json=update_payload,
                headers=self._get_auth_headers(),
                timeout=30
            )
            
            if response.status_code in [200, 204]:
                return True
            else:
                logger.debug(f"Erro ao atualizar atributos: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.debug(f"Exceção ao atualizar atributos: {e}")
            return False
    
    def _prepare_html_content(self, html_content: str) -> str:
        """
        Prepara o conteúdo HTML para envio.
        
        O HTML é passado como string para o JSON. O módulo `json` do Python
        já faz o escape correto de caracteres especiais automaticamente,
        incluindo aspas, barras invertidas, quebras de linha, etc.
        
        AMPScript (sintaxe %%[ ... ]%%) é preservado naturalmente pois
        são apenas caracteres de texto que serão escapados corretamente.
        
        Args:
            html_content: Conteúdo HTML bruto (pode conter AMPScript).
            
        Returns:
            HTML pronto para inclusão no JSON.
        """
        if not html_content:
            raise ValueError("Conteúdo HTML não pode ser vazio")
        
        # O Python json.dumps() já faz o escape correto automaticamente
        # Não precisamos fazer nenhuma manipulação manual
        return html_content
    
    def _generate_text_version(self, html_content: str) -> str:
        """
        Gera a versão texto (plain text) do email a partir do HTML.
        
        Converte o HTML para texto simples e adiciona o endereço postal
        obrigatório pela lei CAN-SPAM, usando os campos de personalização
        do SFMC (%%Member_Busname%%, etc.).
        
        Args:
            html_content: Conteúdo HTML do email.
            
        Returns:
            Versão texto do email com endereço CAN-SPAM.
        """
        text = html_content
        
        # Converter <br> e <br/> em quebras de linha
        text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
        
        # Converter </p>, </div>, </tr>, </td>, </li> em quebras de linha
        text = re.sub(r'</(?:p|div|tr|td|li|h[1-6])>', '\n', text, flags=re.IGNORECASE)
        
        # Extrair texto de links <a href="url">texto</a> -> texto (url)
        text = re.sub(r'<a[^>]*href=["\']([^"\']*)["\'][^>]*>(.*?)</a>', r'\2 (\1)', text, flags=re.IGNORECASE | re.DOTALL)
        
        # Remover todas as tags HTML restantes
        text = re.sub(r'<[^>]+>', '', text)
        
        # Decodificar entidades HTML (&amp; -> &, &nbsp; -> espaço, etc.)
        text = unescape(text)
        
        # Substituir &nbsp; remanescentes e espaços não-quebráveis
        text = text.replace('\xa0', ' ')
        
        # Limpar espaços em branco extras em cada linha
        lines = [line.strip() for line in text.split('\n')]
        
        # Remover linhas que contêm apenas URLs entre parênteses (ex: redes sociais do rodapé)
        cleaned_lines = []
        for line in lines:
            # Pular linhas que são apenas "(https://...)" — links de ícones sem texto
            if re.match(r'^\(https?://[^\)]+\)\s*$', line):
                continue
            cleaned_lines.append(line)
        
        text = '\n'.join(cleaned_lines)
        
        # Limpar múltiplas quebras de linha consecutivas (max 2)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remover linhas em branco no início e fim
        text = text.strip()
        
        # Adicionar o endereço postal CAN-SPAM obrigatório
        canspam_footer = (
            "\n\n---\n"
            "This email was sent by: %%Member_Busname%%\n"
            "%%Member_Addr%% %%Member_City%%, %%Member_State%%, "
            "%%Member_PostalCode%%, %%Member_Country%%"
        )
        
        text += canspam_footer
        
        return text
    
    def _create_asset_payload(
        self,
        nome: str,
        html_content: str,
        folder_id: Optional[int] = None,
        description: Optional[str] = None,
        attributes: Optional[Dict[str, str]] = None,
        subject_line: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Cria o payload JSON para criação do asset no Content Builder.
        
        Args:
            nome: Nome do asset no Content Builder.
            html_content: Conteúdo HTML do email.
            folder_id: ID da pasta no Content Builder (opcional).
            description: Descrição do asset (opcional).
            attributes: Dicionário com atributos customizados do email (opcional).
                       Ex: {"Parâmetro 1": "valor1", "Parâmetro 2": "valor2"}
            
        Returns:
            Dicionário com o payload formatado.
        """
        payload = {
            "name": nome,
            "channels": {
                "email": True,
                "web": False
            },
            "views": {
                "html": {
                    "content": self._prepare_html_content(html_content)
                },
                "text": {
                    "content": self._generate_text_version(html_content)
                },
                "subjectline": {
                    "content": subject_line if subject_line else nome
                }
            },
            "assetType": {
                "name": self.ASSET_TYPE_NAME,
                "id": self.ASSET_TYPE_HTML_EMAIL
            }
        }
        
        # Adicionar pasta se especificada
        if folder_id:
            payload["category"] = {
                "id": folder_id
            }
        
        # Adicionar descrição se especificada
        if description:
            payload["description"] = description
        
        # Adicionar atributos customizados de email (__AdditionalEmailAttribute1-5)
        # Baseado na documentação: https://developer.salesforce.com/docs/marketing/marketing-cloud/references/mc_rest_assets/createAsset.html
        # Os atributos devem estar dentro de data.email.attributes como um array de objetos {name, value}
        if attributes:
            atributos_preenchidos = {k: v for k, v in attributes.items() if v}
            
            if atributos_preenchidos:
                # Mapear nomes amigáveis para nomes técnicos do SFMC
                attribute_mapping = {
                    "Parâmetro 1": "__AdditionalEmailAttribute1",
                    "Parâmetro 2": "__AdditionalEmailAttribute2",
                    "Parâmetro 3": "__AdditionalEmailAttribute3",
                    "Parâmetro 4": "__AdditionalEmailAttribute4",
                    "Parâmetro 5": "__AdditionalEmailAttribute5",
                }
                
                # Construir lista de atributos no formato correto da API
                attributes_list = []
                for key, value in atributos_preenchidos.items():
                    attr_name = attribute_mapping.get(key, key)
                    attributes_list.append({
                        "name": attr_name,
                        "value": str(value),
                        "attributeType": "text",
                        "channel": "email"
                    })
                
                # Estrutura correta: data.email.attributes como array
                payload["data"] = {
                    "email": {
                        "attributes": attributes_list
                    }
                }
        
        return payload
    
    def upload_html(
        self,
        nome: str,
        html_content: str,
        folder_id: Optional[int] = None,
        description: Optional[str] = None,
        attributes: Optional[Dict[str, str]] = None,
        subject_line: Optional[str] = None,
        _retry_count: int = 0
    ) -> Dict[str, Any]:
        """
        Envia um HTML para o Content Builder do SFMC.
        
        Args:
            nome: Nome do asset no Content Builder.
            html_content: Conteúdo HTML do email (pode conter AMPScript).
            folder_id: ID da pasta no Content Builder (opcional).
            description: Descrição do asset (opcional).
            attributes: Dicionário com atributos customizados do email (opcional).
                       Ex: {"Parâmetro 1": "valor1", "Parâmetro 2": "valor2"}
            _retry_count: Contador interno de retries (não usar externamente).
            
        Returns:
            Dicionário com resultado:
            - success: bool indicando sucesso
            - asset_id: ID do asset criado (se sucesso)
            - asset_url: URL do asset no Content Builder (se sucesso)
            - error: Mensagem de erro (se falha)
            - response: Resposta completa da API (para debug)
        """
        MAX_RETRIES = 1
        
        logger.info(f"Iniciando upload do HTML: '{nome}'")
        

        
        # Validar HTML
        if not html_content or not html_content.strip():
            return {
                "success": False,
                "error": "Conteúdo HTML não pode ser vazio",
                "response": None
            }
        
        # Autenticar (usa cache se token válido)
        if not self._authenticate():
            return {
                "success": False,
                "error": "Falha na autenticação com SFMC",
                "response": None
            }
        
        # Construir endpoint usando rest_instance_url da autenticação
        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/assets"
        
        # Criar payload
        payload = self._create_asset_payload(
            nome=nome,
            html_content=html_content,
            folder_id=folder_id,
            description=description,
            attributes=attributes,
            subject_line=subject_line
        )
        
        try:
            logger.info(f"Enviando requisição para: {endpoint}")
            logger.debug(f"Tamanho do HTML: {len(html_content)} caracteres")
            
            response = requests.post(
                endpoint,
                json=payload,
                headers=self._get_auth_headers(),
                timeout=60
            )
            
            # Sucesso - Asset criado
            if response.status_code in [200, 201]:
                data = response.json()
                asset_id = data.get('id')
                
                logger.info(
                    f"Asset criado com sucesso! "
                    f"ID: {asset_id}, Nome: '{nome}'"
                )
                
                # Se houver atributos, tentar atualizar o asset para definir os atributos
                if attributes:
                    logger.info("Tentando atualizar atributos do email após criação...")
                    update_result = self._update_email_attributes(asset_id, attributes)
                    if update_result:
                        logger.info("Atributos atualizados com sucesso")
                    else:
                        logger.warning("Não foi possível atualizar atributos via API")
                
                return {
                    "success": True,
                    "asset_id": asset_id,
                    "asset_name": data.get('name'),
                    "customer_key": data.get('customerKey'),
                    "response": data
                }
            
            # Token expirado - tentar renovar e retry
            elif response.status_code == 401:
                logger.warning("Token expirado ou inválido (401 Unauthorized)")
                
                if _retry_count < MAX_RETRIES:
                    logger.info("Tentando renovar token e reenviar...")
                    
                    # Forçar renovação do token
                    if self._authenticate(force_refresh=True):
                        return self.upload_html(
                            nome=nome,
                            html_content=html_content,
                            folder_id=folder_id,
                            description=description,
                            attributes=attributes,
                            subject_line=subject_line,
                            _retry_count=_retry_count + 1
                        )
                
                return {
                    "success": False,
                    "error": "Falha de autenticação após retry",
                    "response": response.text
                }
            
            # Outros erros
            else:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get('message', error_json)
                    
                    # Extrair validationErrors específicos se houver
                    val_errors = error_json.get('validationErrors')
                    if val_errors and isinstance(val_errors, list):
                        erros_msg = " | ".join([f"{v.get('message', '')} (Code: {v.get('errorcode', '')})" for v in val_errors])
                        if erros_msg:
                            error_detail = f"{error_detail} -> {erros_msg}"
                            
                        # Verificar se o erro é de nome duplicado (118039)
                        if any(v.get('errorcode') == 118039 for v in val_errors):
                            if _retry_count < MAX_RETRIES:
                                logger.info(f"Asset '{nome}' já existe. Tentando buscar e atualizar...")
                                return self._update_existing_asset(nome, payload, attributes, _retry_count)
                            else:
                                logger.error(f"Falha ao atualizar asset existente após retry.")
                except Exception:
                    pass

                # Mensagem específica para erro de permissão
                if response.status_code == 403:
                    error_hint = (
                        "Insufficient Privileges to complete this action. "
                        "Verifique o Installed Package no SFMC: habilite "
                        "Content Builder/Assets (Read/Write) e confirme o MID "
                        "da Business Unit no SFMC_ACCOUNT_ID."
                    )
                    logger.error(
                        f"Erro ao criar asset. Status: 403. Detalhes: {error_detail}"
                    )
                    return {
                        "success": False,
                        "error": f"Erro HTTP 403: {error_hint}",
                        "response": response.text
                    }

                logger.error(
                    f"Erro ao criar asset. "
                    f"Status: {response.status_code}. "
                    f"Detalhes: {error_detail}"
                )

                return {
                    "success": False,
                    "error": f"Erro HTTP {response.status_code}: {error_detail}",
                    "response": response.text
                }
                
        except requests.exceptions.Timeout:
            logger.error("Timeout ao enviar HTML para SFMC")
            return {
                "success": False,
                "error": "Timeout na requisição",
                "response": None
            }
        except requests.exceptions.RequestException as e:
            logger.error(f"Erro de conexão: {e}")
            return {
                "success": False,
                "error": f"Erro de conexão: {str(e)}",
                "response": None
            }
        except json.JSONDecodeError as e:
            logger.error(f"Erro ao processar resposta JSON: {e}")
            return {
                "success": False,
                "error": f"Erro ao processar resposta: {str(e)}",
                "response": None
            }

    def _update_existing_asset(
        self,
        nome: str,
        payload: Dict[str, Any],
        attributes: Optional[Dict[str, str]],
        _retry_count: int
    ) -> Dict[str, Any]:
        """
        Busca um asset existente pelo nome e o atualiza via PUT.
        """
        import urllib.parse
        
        # 1. Buscar o asset ID
        query = urllib.parse.quote(f"name eq '{nome}'")
        search_endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/assets?$filter={query}"
        
        try:
            search_response = requests.get(
                search_endpoint,
                headers=self._get_auth_headers(),
                timeout=30
            )
            
            if search_response.status_code != 200:
                return {
                    "success": False,
                    "error": f"Erro ao buscar asset existente: {search_response.status_code}",
                    "response": search_response.text
                }
                
            search_data = search_response.json()
            items = search_data.get('items', [])
            
            if not items:
                return {
                    "success": False,
                    "error": f"Asset '{nome}' não encontrado na busca, mesmo após erro de duplicidade.",
                    "response": None
                }
            
            asset_id = items[0].get('id')
            customer_key = items[0].get('customerKey')
            
            # 2. Fazer PUT para atualizar (manter customerKey obrigatório para update)
            update_endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/assets/{asset_id}"
            
            # Adicionar customerKey no payload e ID (necessário para PUT)
            payload['id'] = asset_id
            payload['customerKey'] = customer_key
            
            logger.info(f"Atualizando asset existente ID {asset_id} via PUT...")
            
            update_response = requests.put(
                update_endpoint,
                json=payload,
                headers=self._get_auth_headers(),
                timeout=60
            )
            
            if update_response.status_code in [200, 204]:
                logger.info(f"Asset ID {asset_id} atualizado com sucesso!")
                
                # Atualizar atributos se existirem
                if attributes:
                    logger.info("Atualizando atributos do asset sobreescrito...")
                    self._update_email_attributes(asset_id, attributes)
                    
                return {
                    "success": True,
                    "asset_id": asset_id,
                    "asset_name": nome,
                    "customer_key": customer_key,
                    "response": update_response.json() if update_response.content else {}
                }
            else:
                return {
                    "success": False,
                    "error": f"Falha no PUT (atualização): HTTP {update_response.status_code} - {update_response.text}",
                    "response": update_response.text
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Erro inesperado no update_existing_asset: {str(e)}",
                "response": None
            }
    
    def _create_sms_payload(
        self,
        nome: str,
        message_content: str,
        folder_id: Optional[int] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Cria o payload JSON para criação de um asset de Mensagem SMS.
        Asset type 230 = jsonmessage.
        Requisito do Content Builder: texto em views.sMS e render de HTML em content.
        """
        html_preview = _SMS_HTML_PREVIEW_TEMPLATE.replace("{sms_text}", message_content)
        
        payload = {
            "name": nome,
            "assetType": {
                "name": self.ASSET_TYPE_SMS_NAME,
                "id": self.ASSET_TYPE_SMS_MESSAGE
            },
            "views": {
                "sMS": {
                    "content": html_preview,
                    "meta": {
                        "options": {
                            "customBlockData": {
                                "display:message": message_content,
                                "template": "sms",
                                "channel": "sms"
                            }
                        }
                    }
                }
            }
        }
        
        if folder_id:
            payload["category"] = {
                "id": folder_id
            }
        
        if description:
            payload["description"] = description
            
        return payload

    def upload_sms(
        self,
        nome: str,
        message_content: str,
        folder_id: Optional[int] = None,
        description: Optional[str] = None,
        _retry_count: int = 0
    ) -> Dict[str, Any]:
        """
        Envia uma Mensagem SMS para o Content Builder do SFMC.
        
        Args:
            nome: Nome do asset SMS no Content Builder.
            message_content: Texto da mensagem SMS.
            folder_id: ID da pasta no Content Builder (opcional).
            description: Descrição do asset (opcional).
            _retry_count: Contador interno de retries (não usar externamente).
            
        Returns:
            Dicionário com resultado (similar a upload_html).
        """
        MAX_RETRIES = 1
        logger.info(f"Iniciando upload de SMS: '{nome}'")
        
        if not message_content or not message_content.strip():
            return {
                "success": False,
                "error": "Conteúdo SMS não pode ser vazio",
                "response": None
            }
        
        if not self._authenticate():
            return {
                "success": False,
                "error": "Falha na autenticação com SFMC",
                "response": None
            }
        
        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/assets"
        
        payload = self._create_sms_payload(
            nome=nome,
            message_content=message_content,
            folder_id=folder_id,
            description=description
        )
        
        try:
            logger.info(f"Enviando requisição (SMS) para: {endpoint}")
            
            response = requests.post(
                endpoint,
                json=payload,
                headers=self._get_auth_headers(),
                timeout=60
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                asset_id = data.get('id')
                logger.info(f"Asset SMS criado com sucesso! ID: {asset_id}, Nome: '{nome}'")
                return {
                    "success": True,
                    "asset_id": asset_id,
                    "asset_name": data.get('name'),
                    "customer_key": data.get('customerKey'),
                    "response": data
                }
            
            elif response.status_code == 401:
                logger.warning("Token expirado (401 Unauthorized)")
                if _retry_count < MAX_RETRIES:
                    if self._authenticate(force_refresh=True):
                        return self.upload_sms(nome, message_content, folder_id, description, _retry_count + 1)
                return {"success": False, "error": "Falha de autenticação após retry.", "response": response.text}
            
            else:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get('message', error_json)
                    val_errors = error_json.get('validationErrors')
                    if val_errors and isinstance(val_errors, list):
                        erros_msg = " | ".join([f"{v.get('message', '')} (Code: {v.get('errorcode', '')})" for v in val_errors])
                        if erros_msg:
                            error_detail = f"{error_detail} -> {erros_msg}"
                            
                        # Editar update: se ja existir chama update
                        if any(v.get('errorcode') == 118039 for v in val_errors):
                            if _retry_count < MAX_RETRIES:
                                logger.info(f"Asset SMS '{nome}' já existe. Tentando buscar e atualizar...")
                                return self._update_existing_asset(nome, payload, None, _retry_count)
                            else:
                                logger.error(f"Falha ao atualizar asset existente após retry.")
                except Exception:
                    pass

                return {"success": False, "error": f"Erro HTTP {response.status_code}: {error_detail}", "response": response.text}
                
        except Exception as e:
            logger.error(f"Erro inesperado no envio de SMS: {str(e)}")
            return {"success": False, "error": str(e), "response": None}

    def upload_html_batch(
        self,
        items: list,
        folder_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Envia múltiplos HTMLs para o Content Builder em lote.
        
        Args:
            items: Lista de dicionários com 'nome' e 'html_content'.
            folder_id: ID da pasta no Content Builder (aplicado a todos).
            
        Returns:
            Dicionário com resultados:
            - total: Total de itens processados
            - success_count: Quantidade de sucessos
            - error_count: Quantidade de erros
            - results: Lista de resultados individuais
        """
        results = []
        success_count = 0
        error_count = 0
        
        logger.info(f"Iniciando upload em lote de {len(items)} HTMLs")
        
        for idx, item in enumerate(items, 1):
            nome = item.get('nome', f'HTML_{idx}')
            html_content = item.get('html_content', '')
            description = item.get('description')
            
            logger.info(f"Processando item {idx}/{len(items)}: '{nome}'")
            
            result = self.upload_html(
                nome=nome,
                html_content=html_content,
                folder_id=folder_id,
                description=description
            )
            
            result['nome'] = nome
            results.append(result)
            
            if result['success']:
                success_count += 1
            else:
                error_count += 1
        
        logger.info(
            f"Upload em lote concluído. "
            f"Sucesso: {success_count}, Erros: {error_count}"
        )
        
        return {
            "total": len(items),
            "success_count": success_count,
            "error_count": error_count,
            "results": results
        }
    
    def upload_image(
        self,
        nome: str,
        file_content: bytes,
        extension: str,
        folder_id: Optional[int] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Envia uma imagem para o Content Builder do SFMC.
        
        Args:
            nome: Nome do asset no Content Builder.
            file_content: Conteúdo binário da imagem.
            extension: Extensão da imagem (png, jpg, jpeg, gif).
            folder_id: ID da pasta no Content Builder (opcional).
            description: Descrição do asset (opcional).
            
        Returns:
            Dicionário com resultado da operação.
        """
        import base64
        
        logger.info(f"Iniciando upload de imagem: '{nome}'")
        
        if not file_content:
            return {
                "success": False,
                "error": "Conteúdo da imagem não pode ser vazio",
                "response": None
            }
            
        if not self._authenticate():
            return {
                "success": False,
                "error": "Falha na autenticação com SFMC",
                "response": None
            }
            
        extension = extension.lower().strip('.')
        if extension in ['jpg', 'jpeg']:
            asset_type_id = 23
            asset_type_name = "jpg"
        elif extension == 'png':
            asset_type_id = 28
            asset_type_name = "png"
        elif extension == 'gif':
            asset_type_id = 20
            asset_type_name = "gif"
        else:
            return {
                "success": False,
                "error": f"Extensão de imagem não suportada: {extension}",
                "response": None
            }
            
        b64_content = base64.b64encode(file_content).decode('utf-8')
        
        payload = {
            "name": nome,
            "assetType": {
                "name": asset_type_name,
                "id": asset_type_id
            },
            "file": b64_content,
            "fileProperties": {
                "extension": extension
            }
        }
        
        if folder_id:
            payload["category"] = {"id": folder_id}
            
        if description:
            payload["description"] = description
            
        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/assets"
        
        try:
            logger.info(f"Enviando requisição de imagem para: {endpoint}")
            
            response = requests.post(
                endpoint,
                json=payload,
                headers=self._get_auth_headers(),
                timeout=60
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                asset_id = data.get('id')
                
                logger.info(f"Imagem criada com sucesso! ID: {asset_id}, Nome: '{nome}'")
                
                return {
                    "success": True,
                    "asset_id": asset_id,
                    "asset_name": data.get('name'),
                    "customer_key": data.get('customerKey'),
                    "response": data
                }
            else:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get('message', error_json)
                except Exception:
                    pass
                    
                logger.error(f"Erro ao criar imagem. Status: {response.status_code}. Detalhes: {error_detail}")
                
                return {
                    "success": False,
                    "error": f"Erro HTTP {response.status_code}: {error_detail}",
                    "response": response.text
                }
                
        except Exception as e:
            logger.error(f"Erro nas requisições do upload de imagem: {e}")
            return {
                "success": False,
                "error": str(e),
                "response": None
            }
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Testa a conexão com o SFMC.
        
        Útil para verificar se as credenciais estão corretas antes
        de iniciar um processo de upload em lote.
        
        Returns:
            Dicionário com status da conexão.
        """
        logger.info("Testando conexão com SFMC...")
        
        if self._authenticate(force_refresh=True):
            return {
                "success": True,
                "message": "Conexão com SFMC estabelecida com sucesso",
                "rest_instance_url": self._rest_instance_url
            }
        else:
            return {
                "success": False,
                "message": "Falha ao conectar com SFMC. Verifique as credenciais."
            }
    
    def get_root_folder_id(self) -> Optional[int]:
        """
        Obtém o ID da pasta raiz do Content Builder.
        
        Returns:
            ID da pasta raiz ou None se falhar.
        """
        # Verificar cache
        if "_root_folder_id" in self._folder_cache:
            return self._folder_cache["_root_folder_id"]
        
        logger.info("Buscando pasta raiz do Content Builder...")
        
        if not self._authenticate():
            return None
        
        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/categories"

        try:
            # Passo 1: buscar "Content Builder" pelo nome via filtro
            response = requests.get(
                endpoint,
                params={"$filter": "name eq 'Content Builder'", "$pageSize": 50},
                headers=self._get_auth_headers(),
                timeout=30
            )

            if response.status_code == 200:
                items = response.json().get('items', [])
                for item in items:
                    if item.get('name') == 'Content Builder':
                        root_id = item.get('id')
                        logger.info(
                            f"Pasta raiz encontrada pelo filtro: "
                            f"ID {root_id}, parentId={item.get('parentId')}"
                        )
                        self._folder_cache["_root_folder_id"] = root_id
                        return root_id
                logger.debug(
                    f"Filtro 'Content Builder' retornou {len(items)} itens, "
                    f"nenhum com nome exato."
                )

            # Passo 2: buscar SEM filtro e procurar "Content Builder"
            # ou item com parentId == 0 (percorre múltiplas páginas)
            page = 1
            all_items = []
            while page <= 10:
                response = requests.get(
                    endpoint,
                    params={"$pageSize": 200, "$page": page},
                    headers=self._get_auth_headers(),
                    timeout=30
                )

                if response.status_code != 200:
                    break

                data = response.json()
                items = data.get('items', [])
                all_items.extend(items)

                # Procurar "Content Builder" pelo nome exato
                for item in items:
                    if item.get('name') == 'Content Builder':
                        root_id = item.get('id')
                        logger.info(
                            f"Pasta raiz encontrada (sem filtro): "
                            f"ID {root_id}, parentId={item.get('parentId')}"
                        )
                        self._folder_cache["_root_folder_id"] = root_id
                        return root_id

                total = data.get('count', len(items))
                if len(items) < 200 or page * 200 >= total:
                    break
                page += 1

            # Passo 3: fallback — item com parentId == 0
            for item in all_items:
                if item.get('parentId', -1) == 0:
                    root_id = item.get('id')
                    logger.info(
                        f"Pasta raiz (parentId=0): "
                        f"ID {root_id} - '{item.get('name')}'"
                    )
                    self._folder_cache["_root_folder_id"] = root_id
                    return root_id

            # Último recurso: usar parentId do primeiro item
            if all_items:
                root_id = all_items[0].get('parentId') or all_items[0].get('id')
                logger.warning(
                    f"Usando fallback: ID {root_id} "
                    f"(parentId do primeiro item '{all_items[0].get('name')}')"
                )
                self._folder_cache["_root_folder_id"] = root_id
                return root_id

            logger.warning("Não foi possível encontrar pasta raiz do Content Builder")
            return None

        except Exception as e:
            logger.error(f"Erro ao buscar pasta raiz: {e}")
            return None
    
    def create_folder(
        self,
        folder_name: str,
        parent_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Cria uma pasta (category) no Content Builder.
        
        Args:
            folder_name: Nome da pasta a ser criada.
            parent_id: ID da pasta pai (None = usa pasta raiz automaticamente).
            
        Returns:
            Dicionário com resultado:
            - success: bool indicando sucesso
            - folder_id: ID da pasta criada (se sucesso)
            - error: Mensagem de erro (se falha)
        """
        logger.info(f"Criando pasta no Content Builder: '{folder_name}'")
        
        # Autenticar
        if not self._authenticate():
            return {
                "success": False,
                "error": "Falha na autenticação com SFMC",
                "folder_id": None
            }
        
        # Se parent_id não foi especificado, buscar a pasta raiz
        if parent_id is None:
            parent_id = self.get_root_folder_id()
            if parent_id is None:
                logger.warning("Não foi possível obter pasta raiz. Tentando criar sem parentId...")
        
        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/categories"
        
        payload = {
            "name": folder_name,
            "parentId": parent_id
        }
        
        try:
            response = requests.post(
                endpoint,
                json=payload,
                headers=self._get_auth_headers(),
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                folder_id = data.get('id')
                
                logger.info(f"Pasta criada com sucesso! ID: {folder_id}, Nome: '{folder_name}'")
                
                # Armazenar em cache
                self._folder_cache[folder_name] = folder_id
                
                return {
                    "success": True,
                    "folder_id": folder_id,
                    "folder_name": folder_name,
                    "response": data
                }
            else:
                error_detail = response.text
                try:
                    error_json = response.json()
                    error_detail = error_json.get('message', error_json)
                except Exception:
                    pass
                
                logger.error(f"Erro ao criar pasta. Status: {response.status_code}. Detalhes: {error_detail}")
                
                return {
                    "success": False,
                    "error": f"Erro HTTP {response.status_code}: {error_detail}",
                    "folder_id": None
                }
                
        except Exception as e:
            logger.error(f"Erro ao criar pasta: {e}")
            return {
                "success": False,
                "error": str(e),
                "folder_id": None
            }
    
    def find_folder(self, folder_name: str) -> Optional[int]:
        """
        Busca uma pasta pelo nome no Content Builder.
        
        Args:
            folder_name: Nome da pasta a ser buscada.
            
        Returns:
            ID da pasta se encontrada, None caso contrário.
        """
        # Verificar cache primeiro
        if folder_name in self._folder_cache:
            return self._folder_cache[folder_name]
        
        logger.info(f"Buscando pasta no Content Builder: '{folder_name}'")
        
        # Autenticar
        if not self._authenticate():
            return None
        
        # Buscar pasta pelo nome usando o endpoint de query
        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/categories"
        
        params = {
            "$filter": f"name eq '{folder_name}'"
        }
        
        try:
            response = requests.get(
                endpoint,
                params=params,
                headers=self._get_auth_headers(),
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                items = data.get('items', [])
                
                if items:
                    folder_id = items[0].get('id')
                    logger.info(f"Pasta encontrada! ID: {folder_id}")
                    
                    # Armazenar em cache
                    self._folder_cache[folder_name] = folder_id
                    return folder_id
                else:
                    logger.info(f"Pasta '{folder_name}' não encontrada")
                    return None
            else:
                logger.warning(f"Erro ao buscar pasta. Status: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Erro ao buscar pasta: {e}")
            return None
    
    def list_folders(
        self,
        parent_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Lista as pastas filhas diretas de um parent específico no Content Builder.

        Se `parent_id` não for informado, usa a pasta raiz do Content Builder
        (resolvida via `get_root_folder_id`).

        Args:
            parent_id: ID da pasta pai. None usa a raiz do Content Builder.

        Returns:
            Dicionário com:
            - success: bool
            - parent_id: int (id efetivamente usado)
            - folders: list[{id, name, parentId}]
            - error: str (se falha)
        """
        if not self._authenticate():
            return {
                "success": False,
                "error": "Falha na autenticação com SFMC",
                "parent_id": parent_id,
                "folders": [],
            }

        effective_parent = parent_id
        if effective_parent is None:
            effective_parent = self.get_root_folder_id()
            if effective_parent is None:
                return {
                    "success": False,
                    "error": "Não foi possível obter a pasta raiz do Content Builder",
                    "parent_id": None,
                    "folders": [],
                }

        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/categories"

        try:
            all_items: list[dict] = []
            page = 1
            page_size = 200
            max_pages = 20

            while page <= max_pages:
                response = requests.get(
                    endpoint,
                    params={
                        "$filter": f"parentId eq {effective_parent}",
                        "$pageSize": page_size,
                        "$page": page,
                    },
                    headers=self._get_auth_headers(),
                    timeout=30,
                )

                if response.status_code != 200:
                    if page == 1:
                        return {
                            "success": False,
                            "error": f"Erro HTTP {response.status_code}: {response.text}",
                            "parent_id": effective_parent,
                            "folders": [],
                        }
                    break

                data = response.json()
                items = data.get("items", [])
                for item in items:
                    # Em alguns casos o filtro server-side retorna itens com
                    # parentId diferente; revalida client-side por segurança.
                    if item.get("parentId") != effective_parent:
                        continue
                    all_items.append({
                        "id": item.get("id"),
                        "name": item.get("name"),
                        "parentId": item.get("parentId"),
                    })

                total = data.get("count", len(items))
                if len(items) < page_size or page * page_size >= total:
                    break
                page += 1

            all_items.sort(key=lambda f: (f.get("name") or "").lower())

            return {
                "success": True,
                "parent_id": effective_parent,
                "folders": all_items,
            }
        except Exception as e:
            logger.error(f"Erro ao listar pastas (parent_id={effective_parent}): {e}")
            return {
                "success": False,
                "error": str(e),
                "parent_id": effective_parent,
                "folders": [],
            }

    def get_or_create_folder(
        self,
        folder_name: str,
        parent_id: Optional[int] = None
    ) -> Optional[int]:
        """
        Busca uma pasta pelo nome ou cria se não existir.
        
        Args:
            folder_name: Nome da pasta.
            parent_id: ID da pasta pai (None = raiz).
            
        Returns:
            ID da pasta (existente ou criada), None se falhar.
        """
        # Verificar cache primeiro
        if folder_name in self._folder_cache:
            logger.info(f"Pasta '{folder_name}' encontrada no cache (ID: {self._folder_cache[folder_name]})")
            return self._folder_cache[folder_name]
        
        # Buscar pasta existente
        folder_id = self.find_folder(folder_name)
        
        if folder_id:
            return folder_id
        
        # Criar pasta se não existir
        logger.info(f"Pasta '{folder_name}' não existe. Criando...")
        result = self.create_folder(folder_name, parent_id)
        
        if result['success']:
            return result['folder_id']
        else:
            logger.error(f"Falha ao criar pasta '{folder_name}': {result['error']}")
            return None


    def find_folder_in_parent(
        self,
        folder_name: str,
        parent_id: int
    ) -> Optional[int]:
        """
        Busca uma pasta pelo nome dentro de um parent específico.

        Usa múltiplas estratégias para contornar limitações da API do SFMC:
        1. Filtro por parentId → lista filhos do parent, valida nome client-side
        2. Filtro por nome → valida parentId client-side
        3. Sem filtro (brute-force) → busca todas as categorias

        Args:
            folder_name: Nome da pasta.
            parent_id: ID da pasta pai onde buscar.

        Returns:
            ID da pasta se encontrada, None caso contrário.
        """
        cache_key = f"parent:{parent_id}/{folder_name}"
        if cache_key in self._folder_cache:
            return self._folder_cache[cache_key]

        logger.info(f"Buscando '{folder_name}' dentro da pasta ID {parent_id}...")

        if not self._authenticate():
            return None

        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/categories"

        # Múltiplas estratégias de busca (do mais eficiente ao mais amplo)
        strategies = [
            f"parentId eq {parent_id}",    # Lista filhos do parent
            f"name eq '{folder_name}'",    # Busca por nome
            None,                           # Sem filtro (brute-force)
        ]

        for strategy in strategies:
            label = strategy or "sem filtro"
            page = 1
            page_size = 200
            max_pages = 10  # Limite de segurança

            try:
                while page <= max_pages:
                    params = {"$pageSize": page_size, "$page": page}
                    if strategy:
                        params["$filter"] = strategy

                    response = requests.get(
                        endpoint,
                        params=params,
                        headers=self._get_auth_headers(),
                        timeout=30,
                    )

                    if response.status_code != 200:
                        logger.debug(
                            f"Estratégia '{label}' retornou "
                            f"status {response.status_code}"
                        )
                        break

                    data = response.json()
                    items = data.get("items", [])

                    for item in items:
                        if (
                            item.get("name") == folder_name
                            and item.get("parentId") == parent_id
                        ):
                            folder_id = item.get("id")
                            logger.info(
                                f"'{folder_name}' encontrada! "
                                f"ID: {folder_id} (via {label})"
                            )
                            self._folder_cache[cache_key] = folder_id
                            return folder_id

                    # Paginação
                    total_count = data.get("count", len(items))
                    if (
                        len(items) < page_size
                        or page * page_size >= total_count
                    ):
                        break
                    page += 1

            except Exception as e:
                logger.debug(f"Erro com estratégia '{label}': {e}")
                continue

        logger.info(
            f"'{folder_name}' não encontrada no parent ID {parent_id}"
        )
        return None

    def get_or_create_folder_path(self, path: list) -> Optional[int]:
        """
        Busca ou cria uma hierarquia completa de pastas no Content Builder.

        Percorre o caminho nível por nível a partir da pasta raiz do
        Content Builder. Pastas já existentes são reutilizadas; as que
        não existem são criadas automaticamente.

        Args:
            path: Lista com nomes das pastas, do nível mais externo ao interno.
                  Ex: ["MU", "MU 2026", "Nivel 0"]

        Returns:
            ID da pasta mais interna do caminho, None se falhar.

        Exemplo:
            folder_id = sfmc.get_or_create_folder_path(["MU", "MU 2026", "Nivel 0"])
            # Garante: Content Builder > MU > MU 2026 > Nivel 0
        """
        if not path:
            return self.get_root_folder_id()

        cache_key = f"path:{'|'.join(path)}"
        if cache_key in self._folder_cache:
            cached_id = self._folder_cache[cache_key]
            logger.info(
                f"Caminho '{' > '.join(path)}' no cache (ID: {cached_id})"
            )
            return cached_id

        logger.info(
            f"Resolvendo hierarquia: Content Builder > {' > '.join(path)}"
        )

        # Partir da pasta raiz do Content Builder
        current_parent_id = self.get_root_folder_id()
        if current_parent_id is None:
            logger.error("Não foi possível obter a pasta raiz do Content Builder")
            return None

        logger.info(f"Pasta raiz Content Builder: ID {current_parent_id}")

        current_id = None

        for folder_name in path:
            folder_id = self.find_folder_in_parent(folder_name, current_parent_id)

            if folder_id is None:
                logger.info(
                    f"Criando '{folder_name}' dentro do parent ID "
                    f"{current_parent_id}..."
                )
                result = self.create_folder(folder_name, current_parent_id)

                if result['success']:
                    folder_id = result['folder_id']
                else:
                    # Criação falhou — a pasta pode já existir mas não foi
                    # encontrada pelos filtros da API. Diagnóstico e retry.
                    logger.warning(
                        f"Falha ao criar '{folder_name}': {result['error']}. "
                        f"Executando busca diagnóstica..."
                    )
                    folder_id = self._diagnostic_folder_search(
                        folder_name, current_parent_id
                    )

                    if folder_id is None:
                        logger.error(
                            f"Não foi possível encontrar nem criar "
                            f"'{folder_name}' no parent ID {current_parent_id}"
                        )
                        return None

            current_parent_id = folder_id
            current_id = folder_id

        if current_id:
            self._folder_cache[cache_key] = current_id
            logger.info(
                f"Hierarquia '{' > '.join(path)}' resolvida. "
                f"Pasta final ID: {current_id}"
            )

        return current_id

    def _diagnostic_folder_search(
        self,
        folder_name: str,
        expected_parent_id: int
    ) -> Optional[int]:
        """
        Busca diagnóstica: percorre TODAS as categorias sem filtros,
        logando informações úteis para debug.

        Usado quando find_folder_in_parent e create_folder falham.
        """
        logger.info(
            f"[DIAGNÓSTICO] Buscando '{folder_name}' em todas as categorias..."
        )

        if not self._authenticate():
            return None

        endpoint = f"{self._rest_instance_url.rstrip('/')}/asset/v1/content/categories"

        page = 1
        page_size = 200
        found_items = []
        exact_match = None

        try:
            while page <= 15:  # Max 3000 categorias
                response = requests.get(
                    endpoint,
                    params={"$pageSize": page_size, "$page": page},
                    headers=self._get_auth_headers(),
                    timeout=30,
                )
                if response.status_code != 200:
                    break

                data = response.json()
                items = data.get("items", [])

                for item in items:
                    if item.get("name") == folder_name:
                        found_items.append(item)
                        if item.get("parentId") == expected_parent_id:
                            exact_match = item

                total = data.get("count", len(items))
                if len(items) < page_size or page * page_size >= total:
                    break
                page += 1

        except Exception as e:
            logger.error(f"[DIAGNÓSTICO] Erro: {e}")
            return None

        # Logar todas as ocorrências encontradas
        if found_items:
            logger.info(
                f"[DIAGNÓSTICO] Encontradas {len(found_items)} pasta(s) "
                f"com nome '{folder_name}':"
            )
            for item in found_items:
                marker = " ← MATCH!" if item.get("parentId") == expected_parent_id else ""
                logger.info(
                    f"  ID={item.get('id')}, "
                    f"parentId={item.get('parentId')}{marker}"
                )
            logger.info(f"  parentId esperado: {expected_parent_id}")
        else:
            logger.info(
                f"[DIAGNÓSTICO] Nenhuma pasta '{folder_name}' encontrada "
                f"em todo o Content Builder."
            )

        if exact_match:
            folder_id = exact_match.get("id")
            logger.info(
                f"[DIAGNÓSTICO] Match exato encontrado! ID: {folder_id}"
            )
            cache_key = f"parent:{expected_parent_id}/{folder_name}"
            self._folder_cache[cache_key] = folder_id
            return folder_id

        return None


# =============================================================================
# Exemplo de uso standalone
# =============================================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Salesforce Marketing Cloud Integration Service")
    print("=" * 60)
    
    # Exemplo de HTML com AMPScript
    exemplo_html = """<!doctype html>
<html>
<head>
    <meta charset="utf-8">
    <title>Teste SFMC</title>
</head>
<body>
    <p>Olá, %%=v(@Nome)=%%!</p>
    
    %%[
    VAR @Nome, @Email
    SET @Nome = AttributeValue("FirstName")
    SET @Email = AttributeValue("EmailAddress")
    ]%%
    
    <p>Este é um email de teste enviado via API.</p>
    <p>Seu email é: %%=v(@Email)=%%</p>
</body>
</html>"""

    try:
        # Inicializar serviço
        sfmc = SalesforceMarketingCloudService()
        
        # Testar conexão
        print("\n[1] Testando conexão...")
        test_result = sfmc.test_connection()
        print(f"    Resultado: {test_result['message']}")
        
        if test_result['success']:
            # Upload de exemplo
            print("\n[2] Enviando HTML de teste...")
            result = sfmc.upload_html(
                nome=f"Teste API Python - {datetime.now().strftime('%Y%m%d_%H%M%S')}",
                html_content=exemplo_html,
                description="HTML de teste enviado via sfmc_service.py"
            )
            
            if result['success']:
                print(f"    Sucesso! Asset ID: {result['asset_id']}")
            else:
                print(f"    Erro: {result['error']}")
        
    except ValueError as e:
        print(f"\n[ERRO] Configuração inválida: {e}")
        print("\nVerifique se o arquivo .env está configurado corretamente.")
    except Exception as e:
        print(f"\n[ERRO] Erro inesperado: {e}")