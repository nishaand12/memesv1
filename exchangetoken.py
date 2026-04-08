from helpers import getCreds
from tokenexpiry import makeApiCall

def getLongLivedToken(creds):
    """
    Exchange a short-lived token with a long-lived token
    
    Args:
        creds (dict): Dictionary containing:
            - client_id: Facebook app ID
            - client_secret: Facebook app secret
            - access_token: Short-lived access token
            - endpoint_base: Graph API base URL
            - debug: Debug flag
    
    Returns:
        dict: Response containing the long-lived token or error information
            
    Raises:
        ValueError: If required credentials are missing
        RequestException: If API call fails
    """
    # Validate required credentials
    required_fields = ['client_id', 'client_secret', 'access_token', 'endpoint_base']
    for field in required_fields:
        if field not in creds or not creds[field]:
            raise ValueError(f"Missing required credential: {field}")

    endpointparams = {
        'grant_type': 'fb_exchange_token',
        'client_id': creds['client_id'],
        'client_secret': creds['client_secret'],
        'fb_exchange_token': creds['access_token']
    }

    url = creds['endpoint_base'].rstrip('/') + '/oauth/access_token'

    try:
        response = makeApiCall(url, endpointparams, creds.get('debug', False))
        
        if 'json_data' not in response or 'access_token' not in response['json_data']:
            raise ValueError("Invalid API response format")
            
        return response
        
    except Exception as e:
        print(f"Error exchanging token: {str(e)}")
        raise

# Example usage with better error handling
try:
    creds = getCreds()
    creds['debug'] = 'yes'
    response = getLongLivedToken(creds)
    
    if 'access_token' in response['json_data']:
        print("\nAccess Token Info: ")
        print(response['json_data']['access_token'])
    else:
        print("\nError: Access token not found in response!")
        print("Full API Response: \n", response['json_data_pretty'])
        
except ValueError as ve:
    print(f"Validation error: {str(ve)}")
except Exception as e:
    print(f"Unexpected error: {str(e)}")
