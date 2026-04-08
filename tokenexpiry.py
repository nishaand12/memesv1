from helpers import makeApiCall, getCreds
import datetime

def debugAccessToken( creds ):
    """ Get info on an access token 
    API Endpoint:
        https://graph.facebook.com/debug_token?input_token={input-token}&access_token={valid-access-token}
        
    Returns:
        object: data from the endpoint
    
    """

    endpointParams = dict()
    endpointParams['input_token'] = creds['access_token']
    endpointParams['access_token'] = creds['access_token']

    url = creds['graph_domain'] + 'debug_token'

    return makeApiCall( url, endpointParams, creds['debug'] )



creds = getCreds()
creds['debug'] = 'yes'
response = debugAccessToken(creds)

if 'data' in response['json_data'] and 'data_access_expires_at' in response['json_data']['data']:
    print("\nData Access Expires at: ")
    print(datetime.datetime.fromtimestamp(response['json_data']['data']['data_access_expires_at']).isoformat())
    print("\n Token Expires At: ")
    print(datetime.datetime.fromtimestamp(response['json_data']['data']['expires_at']).isoformat())
else:
    print("\nError: Unable to retrieve expiration data.")