import json
import csv
import os

def extract_node_info():
    """
    Extracts node information from nodes.json and prints it.
    """
    try:
        # Get the directory of the script
        script_dir = os.path.dirname(os.path.abspath(__file__))
        json_file_path = os.path.join(script_dir, 'nodes.json')
        csv_file_path = os.path.join(script_dir, 'nodes_information.csv')

        with open(json_file_path, 'r', encoding='utf-8') as f:
            nodes_data = json.load(f)

        extracted_data = []
        for node in nodes_data:
            display_name = node.get('displayName', 'N/A')
            description = node.get('description', 'N/A')
            extracted_data.append({
                'displayName': display_name,
                'description': description
            })
            try:
                print(f"Node: {display_name}")
                print(f"Description: {description}")
                print("-" * 20)
            except UnicodeEncodeError:
                # Handle cases where the console can't print certain characters
                print(f"Node: {display_name.encode('utf-8', 'ignore').decode('utf-8')}")
                print(f"Description: {description.encode('utf-8', 'ignore').decode('utf-8')}")
                print("-" * 20)

        # Save to CSV
        with open(csv_file_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['displayName', 'description']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            writer.writerows(extracted_data)

        print("\nSuccessfully extracted information for all nodes.")
        print(f"Data also saved to {csv_file_path}")

    except FileNotFoundError:
        print(f"Error: {json_file_path} not found. Make sure the file is in the same directory.")
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from {json_file_path}.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == '__main__':
    extract_node_info()