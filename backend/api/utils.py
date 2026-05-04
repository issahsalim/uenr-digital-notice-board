import requests
import json

def send_push_notification(tokens, title, body, data=None):
    """
    Sends a push notification to one or more Expo Push Tokens.
    
    :param tokens: List of Expo Push Tokens (strings) or a single token string.
    :param title: The title of the notification.
    :param body: The message body of the notification.
    :param data: Optional JSON object with additional metadata.
    """
    if not tokens:
        return
    
    if isinstance(tokens, str):
        tokens = [tokens]
        
    url = "https://exp.host/--/api/v2/push/send"
    
    payload = []
    for token in tokens:
        if not token.startswith("ExponentPushToken"):
            continue
            
        message = {
            "to": token,
            "sound": "default",
            "title": title,
            "body": body,
            "channelId": "default",
        }
        if data:
            message["data"] = data
            
        payload.append(message)
        
    if not payload:
        print("DEBUG: No valid Expo tokens found in the list.")
        return

    print(f"DEBUG: Sending push notification payload: {json.dumps(payload)}")
    
    try:
        response = requests.post(
            url,
            headers={
                "Accept": "application/json",
                "Accept-encoding": "gzip, deflate",
                "Content-Type": "application/json",
            },
            data=json.dumps(payload),
            timeout=10
        )
        print(f"DEBUG: Expo response status: {response.status_code}")
        print(f"DEBUG: Expo response body: {response.text}")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error sending push notification: {e}")
        return None
