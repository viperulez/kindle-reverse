#!/bin/sh

echo "Copying kTerm Folder..."
cp -rf ./kterm /mnt/us/
rm -rf ./kterm

echo "Copying kTerm Scriptlet..."
if [ -f /mnt/us/documents/kTerm.sh ]; then
    rm -rf /mnt/us/documents/kTerm.sh
    sleep 1
fi

cp -ar ./scriptlets/kTerm.sh /mnt/us/documents/kTerm.sh
