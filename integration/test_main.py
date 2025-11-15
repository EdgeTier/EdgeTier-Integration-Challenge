import pytest
from event_handler import BigChatStart, BigChatEnd, BigChatMessage, BigChatTransfer

START_EVENT = {'conversation_id': 7,
               'data': None,
               'event_at': 1763208660,
               'event_name': 'START'}
END_EVENT = {'conversation_id': 1,
             'data': None,
             'event_at': 1763208052,
             'event_name': 'END'}
MESSAGE_EVENT = {'conversation_id': 1,
                 'data': {'message': 'Explicabo veritatis occaecati natus voluptatum debitis blanditiis alias.'},
                 'event_at': 1763207690,
                 'event_name': 'MESSAGE'}
TRANSFER_EVENT = {'conversation_id': 3,
                  'data': {'new_advisor_id': 4, 'old_advisor_id': 9},
                  'event_at': 1763208415,
                  'event_name': 'TRANSFER'}
BAD_EVENT = {'item': 'This is a bad event'}

def test_process_start_event():
    start_event = BigChatStart(START_EVENT)
    assert(start_event.process_event() == True)

def test_process_message_event():
    message_event = BigChatMessage(MESSAGE_EVENT)
    assert(message_event.process_event() == True)

def test_process_transfer_event():
    transfer_event = BigChatTransfer(TRANSFER_EVENT)
    assert(transfer_event.process_event() == True)

def test_process_end_event():
    end_event = BigChatEnd(END_EVENT)
    assert(end_event.process_event() == True)

def test_process_bad_start_event():
    bad_record = BigChatStart(BAD_EVENT)
    with pytest.raises(Exception):
        bad_record.process_event()
