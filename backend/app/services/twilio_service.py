"""
Twilio service — manages outbound calls and TwiML voice agent responses.
"""
from twilio.rest import Client as TwilioClient
from twilio.twiml.voice_response import VoiceResponse, Gather
from app.config import get_settings

settings = get_settings()


def get_twilio_client() -> TwilioClient:
    return TwilioClient(settings.twilio_account_sid, settings.twilio_auth_token)


def initiate_call(to_phone: str, call_session_id: str) -> str:
    """
    Initiate an outbound call to the client.
    Returns Twilio Call SID.
    """
    client = get_twilio_client()
    voice_url = f"{settings.backend_url}/api/calls/voice?session_id={call_session_id}"
    status_url = f"{settings.backend_url}/api/calls/status?session_id={call_session_id}"

    call = client.calls.create(
        to=to_phone,
        from_=settings.twilio_phone_number,
        url=voice_url,
        status_callback=status_url,
        status_callback_method="POST",
        record=True,
        recording_status_callback=f"{settings.backend_url}/api/calls/recording?session_id={call_session_id}",
        recording_status_callback_method="POST",
    )
    return call.sid


def build_question_twiml(question_text: str, session_id: str, question_index: int, is_final: bool = False) -> str:
    """
    Build TwiML for asking a question and gathering speech input.
    """
    response = VoiceResponse()

    if is_final:
        response.say(question_text, voice="Polly.Joanna-Neural", language="en-US")
        response.say("Thank you. Your information has been recorded. Goodbye.", voice="Polly.Joanna-Neural")
        response.hangup()
        return str(response)

    gather = Gather(
        input="speech",
        action=f"{settings.backend_url}/api/calls/gather?session_id={session_id}&question_index={question_index}",
        method="POST",
        timeout=8,
        speech_timeout="auto",
        language="en-US",
    )
    gather.say(question_text, voice="Polly.Joanna-Neural", language="en-US")
    response.append(gather)

    # If no input, re-prompt once
    response.say("I didn't hear a response. Let me ask again.", voice="Polly.Joanna-Neural")
    gather2 = Gather(
        input="speech",
        action=f"{settings.backend_url}/api/calls/gather?session_id={session_id}&question_index={question_index}",
        method="POST",
        timeout=8,
        speech_timeout="auto",
        language="en-US",
    )
    gather2.say(question_text, voice="Polly.Joanna-Neural", language="en-US")
    response.append(gather2)
    response.hangup()

    return str(response)


def build_greeting_twiml(session_id: str) -> str:
    response = VoiceResponse()
    gather = Gather(
        input="speech",
        action=f"{settings.backend_url}/api/calls/gather?session_id={session_id}&question_index=0",
        method="POST",
        timeout=10,
        speech_timeout="auto",
        language="en-US",
    )
    gather.say(
        "Hello, and thank you for taking this call. My name is Hope, and I'm here to help you find housing assistance. "
        "This call will take about 5 minutes. Everything you share is confidential and will be used only to find housing programs for you. "
        "Let's get started. Can you tell me your first and last name?",
        voice="Polly.Joanna-Neural",
        language="en-US",
    )
    response.append(gather)
    response.hangup()
    return str(response)
