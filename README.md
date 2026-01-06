## MCP Search Server
This project is a proof of concept of adding search capability to a LLM using MCP. It is useful 

* With local LLMs as these don't have built in search tools
* With
 cloud LLMs where there is not a built in search tool available
* Where control over the search process is needed. For example, optimising the cost of search (especially search tokens) in a specific domain.

This project uses the Open AI "Completions" API. This works with local LLMs and older Open AI models. Later models need the newer Responses interface, but it is a simple matter to add a new client to the project if required


## Local gpt-oss-120b

This is example of how to run the gpt-oss-120b model on a local workstation using llama.cpp.


     cd ~/llama.cpp/
     ./build/bin/llama-server \
       -m /home/rachel/.cache/llama.cpp/ggml-org_gpt-oss-120b-GGUF_gpt-oss-120b-mxfp4-00001-of-00003.gguf \
       -c 32768 \
       --host 0.0.0.0 \
       --port 8080 \
       -ngl 40 \
       -ot ".ffn_.*_exps.=CPU" \
       -fa 1 \
       -b 2048 \
       -ub 2048 \
       --jinja \
       --threads 12


## MCP server supporting Google search

TODO - add notes about mcp-google-search including GOOGLE_API_KEY and GOOGLE_SEARCH_ENGINE_ID

### Running using MCP inspector

     GOOGLE_API_KEY="REDACTED" \
     GOOGLE_SEARCH_ENGINE_ID="REDACTED" \
     npx @modelcontextprotocol/inspector npx -y @adenot/mcp-google-search



## MCP server supporting "fetch"

TODO - add notes. Note it is needed to allow the LLM to access webpages. XXX chosen as robust  



## Python configuration

      conda create -n mcp-search python=3.13 numpy pandas
      conda activate mcp-search
      pip install -r requirements.txt
      


## Running the script

     ❯ GOOGLE_API_KEY="REDACTED" GOOGLE_SEARCH_ENGINE_ID="REDACTED" python3 src/main.py