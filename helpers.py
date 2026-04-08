import requests
import json
import os

def getCreds():
    creds = {}
    creds['access_token'] = os.environ.get('ACCESS_TOKEN'),'EAANzy9OGFA0BO1uECb8mrwSnIivzZBDx5amyEcFsqP7f25vIPBcyyLAufkVQ8tYnUvhIZCR42yXSXPWmnhvwtdZCZBRoQysDgwdlFSZCSnxQinU09KcMBdQ9ReLNfmD8r9jGh2fhMy8X0V6ArCesbe3fZBkWTDtyj46WWdeXKZB2ZCmrtblahBxU0zVBMhklgsW3OiDmlhEL'
    creds['client_id'] = '1625823758036043'
    creds['client_secret'] = 'c523a8486643652b37e4dca0e1d5706c'
    creds['graph_domain'] = 'https://graph.facebook.com/'
    creds['graph_version'] = 'v22.0'
    creds['endpoint_base'] = creds['graph_domain'] + creds['graph_version'] + '/'
    creds['debug'] = 'no'

    return creds

def makeApiCall(url, endpointParams, debug = 'no'):
    data = requests.get(url, params=endpointParams)  # Fix incorrect API call

    response = {
        'url': url,
        'endpointParams': endpointParams,
        'endpointParamsPretty': json.dumps(endpointParams, indent=4),
        'debug': debug,
        'json_data': json.loads(data.content),
        'json_data_pretty': json.dumps(json.loads(data.content), indent=4)
    }

    if debug == 'yes':
        print("\nURL: ")
        print(response['url'])
        print("\nEndpoint Params: ")
        print(response['endpointParamsPretty'])
        print("\nResponse: ")
        print(response['json_data_pretty'])

    return response