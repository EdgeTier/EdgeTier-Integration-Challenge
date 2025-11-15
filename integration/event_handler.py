"""
Module to process event data from BIG_CHAT_API and post updates to OUR_API

Author: Dave Gavin
Date: 15th Nov 2025
"""

from datetime import datetime

import requests
import logging

FORMAT = "%(asctime)s | %(levelname)-5s | %(message)s"

logging.basicConfig(format=FORMAT, datefmt="%I:%M:%S %p")
logger = logging.getLogger()
logger.setLevel(logging.INFO)

BIG_CHAT_API = "http://localhost:8267"
OUR_API = "http://localhost:8266"

class BigChatEvent():
    """ Base class for BIG_CHAT_API events holding common methods for processing all message types"""

    def __init__(self, event):
        self.event = event  # Attribute for the event

    def create_our_api_agent(self, name, email):
        """ posts a message to OUR_API to create an agent record
            Parameters:
                name: str
                email: str

            Returns agent_id (UUID) of the new agent created
        """

        data = {'name': name,
                'email': email}
        new_agent = requests.post(f"{OUR_API}/agents", json=data)
        return new_agent.json()['agent_id']

    def get_our_api_agent_details(self, agent_name, agent_email):
        """ retrieves all agent data from OUR_API and searches for a matching agent name amd email
        Parameters:
            agent_name: str
            agent_email: str
            
        Returns agent_id (UUID) if found
        """

        agents = requests.get(f"{OUR_API}/agents").json()  # get all agent data from OUR_API
        if agents:
            for agent in agents:
                if agent['name'] == agent_name and agent['email'] == agent_email:
                    return agent['agent_id']

    def get_big_api_agent_details(self, advisor_id):
        """ retrieves all data for a specific advisor BIG_CHAT_API if found
            Parameters:
                advisor_id: int

            Returns advisor data (dictionary)
        """

        advisor_details = requests.get(f"{BIG_CHAT_API}/advisors/{advisor_id}")
        return advisor_details.json()['name'], advisor_details.json()['email_address']

    def find_chat_from_conversation_id(self, conversation_id):
        """ retrieves conversation data for a specific conversation from OUR_API if found
            Parameters:
                conversation_id: int

            Returns conversation data (dictionary)
        """

        chats = requests.get(f"{OUR_API}/chats").json()
        if chats:
            for chat in chats:
                # conversation_id associates a (OUR_API) chat's external_id to a BIG_CHAT_API's conversation
                if chat['external_id'] == str(conversation_id):
                    return chat['chat_id']


class BigChatStart(BigChatEvent):
    """ class for processing START events from BIG_CHAT_API"""

    def process_event(self):
        """ process a START event from BIG_CHAT_API
            Parameters: No parameters
            Returns: True if no failure occurred
        """

        try:
            # conversation_id is the link from a (OUR_API) chat's external_id to a BIG_CHAT_API's conversation
            # First, find the agent associated with the conversation_id in the event
            conversation = requests.get(f"{BIG_CHAT_API}/conversations/{self.event['conversation_id']}")
            if conversation:
                # Then extract agent_name and agent_email to retrieve the associated agent in OUR.=_API
                agent_name, agent_email = self.get_big_api_agent_details(conversation.json()['advisor_id'])
                # using agent_name and agent_email, find the agent record in OUR_API
                agent_id = self.get_our_api_agent_details(agent_name, agent_email)
                if not agent_id:
                    # agent doesn't exist so create it
                    agent_id = self.create_our_api_agent(agent_name, agent_email)
                # construct data argument
                data = {"external_id": str(self.event["conversation_id"]),
                        "started_at": datetime.now().isoformat(),
                        "agent_id": agent_id}
                chat = requests.post(f"{OUR_API}/chats", json=data)
                # get the id of the newly create chat record and log it
                chat_id = chat.json()['chat_id']
                logger.info(f"Created chat {chat_id}.")
            return True
        except Exception as err:
            logger.warning(f"Error in Processing START Event from BIG CHAT: {err=}, {type(err)=}")
            raise


class BigChatEnd(BigChatEvent):
    """ class for processing END events from BIG_CHAT_API"""

    def process_event(self):
        """ process a END event from BIG_CHAT_API
            Parameters: No parameters
            Returns: True if no failure occurred
        """

        try:
            # First, get the OUR_API chat associated with the conversation_id in the event
            chat_id = self.find_chat_from_conversation_id(self.event['conversation_id'])
            if chat_id:
                data = {'ended_at': datetime.now().isoformat()}
                # update the chat record with the ended_at attribute
                requests.patch(f"{OUR_API}/chats/{chat_id}", json=data)
            return True
        except Exception as err:
            logger.warning(f"Error in Processing END Event from BIG CHAT: {err=}, {type(err)=}")
            raise


class BigChatMessage(BigChatEvent):
    """ class for processing MESSAGE events from BIG_CHAT_API"""

    def process_event(self):
        """ process a MESSAGE event from BIG_CHAT_API
            Parameters: No parameters
            Returns: True if no failure occurred
        """

        try:
            # First, get the OUR_API chat associated with the conversation_id in the event
            chat_id = self.find_chat_from_conversation_id(self.event['conversation_id'])
            if chat_id:
                data = {'text': self.event['data']['message'],
                        'sent_at': datetime.now().isoformat()}
                # Post the message to OUR_API. 'chat_id' and 'agent_id' Optional
                requests.post(f"{OUR_API}/chats/{chat_id}/messages", json=data)
            return True
        except Exception as err:
            logger.warning(f"Error in Processing MESSAGE Event from BIG CHAT: {err=}, {type(err)=}")
            raise


class BigChatTransfer(BigChatEvent):
    """ class for processing TRANSFER events from BIG_CHAT_API"""

    def process_event(self):
        """ process a TRANSFER event from BIG_CHAT_API
            Parameters: No parameters
            Returns: True if no failure occurred
        """

        try:
            # First, get the new advisor details from BIG_API
            new_advisor_id = self.event['data']['new_advisor_id']
            new_agent_name, new_agent_email = self.get_big_api_agent_details(new_advisor_id)
            # Then look for that agent in OUR_API
            agent_id = self.get_our_api_agent_details(new_agent_name, new_agent_email)
            if not agent_id:
                # create the agent in OUR_API
                agent_id = self.create_our_api_agent(new_agent_name, new_agent_email)
            # Now get the OUR_API chat associated with the conversation_id in the event
            chat_id = self.find_chat_from_conversation_id(self.event['conversation_id'])
            if chat_id:
                data = {'agent_id': agent_id}
                # Update the chat record with the new agent details
                requests.patch(f"{OUR_API}/chats/{chat_id}", json=data)
            return True
        except Exception as err:
            logger.warning(f"Error in Processing TRANSFER Event from BIG CHAT: {err=}, {type(err)=}")
            raise
