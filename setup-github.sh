#!/bin/bash
# Setup script for Human Router repository
# Run this after creating the repo on GitHub

set -e

cd /home/node/.openclaw/workspace/human-router

echo "=== Human Router Repository Setup ==="
echo ""
echo "1. Create a new public repository on GitHub:"
echo "   - Account: nesbitt-bot"
echo "   - Repo name: human-router"
echo "   - Description: OpenAI-compatible async human response platform"
echo "   - Visibility: Public"
echo ""
echo "2. Add Trance-0 as a collaborator:"
echo "   - Go to: https://github.com/nesbitt-bot/human-router/settings/access"
echo "   - Add collaborator: Trance-0"
echo ""
echo "3. Enable GitHub Pages:"
echo "   - Go to: https://github.com/nesbitt-bot/human-router/settings/pages"
echo "   - Source: Deploy from a branch"
echo "   - Branch: master (or main), folder: / (root)"
echo "   - Custom domain: human-router.nesbitt-bot.github.io"
echo ""
echo "4. Push the code:"
echo "   git remote add origin https://github.com/nesbitt-bot/human-router.git"
echo "   git push -u origin master"
echo ""
echo "5. Verify:"
echo "   - Repo should be at: https://github.com/nesbitt-bot/human-router"
echo "   - Docs should deploy to: https://human-router.nesbitt-bot.github.io"
echo ""
echo "Done! The repository is ready for use."
