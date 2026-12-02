#!/bin/sh
cd ~/sna_final
nice -n 19 ./venv/bin/pip install --index-url https://download.pytorch.org/whl/cpu torch > install_torch.log 2>&1
nice -n 19 ./venv/bin/pip install numpy scipy networkx scikit-learn pandas matplotlib openpyxl pyarrow > install_rest.log 2>&1
./venv/bin/pip freeze > requirements_sna_final.txt
echo done > install.done
