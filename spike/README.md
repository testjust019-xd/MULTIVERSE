# Test de faisabilité

Ce test ouvre la V1. Il se fait avant d'écrire le moteur, la liste des jeux ou le reste.

## Ce qu'il doit prouver

Un jeu NES tourne côté serveur et s'affiche dans un navigateur, avec le son et les touches du clavier.

## Comment juger

Réussi si, sur ta machine de test :

- l'image est fluide, sans saccades visibles ;
- le son n'a pas de coupures ni de décalage gênant avec l'image ;
- les touches répondent sans retard gênant.

Note pour chaque essai : la méthode essayée, ce qui a marché, ce qui a échoué, le ressenti sur la fluidité.

## Si le test échoue

On change de méthode de diffusion avant d'écrire le reste. On ne continue pas en espérant que ça s'arrange.

## Méthodes à essayer, dans cet ordre

1. Images envoyées au navigateur par WebSocket, son joué par le navigateur, touches renvoyées par le même WebSocket.
2. Si la méthode 1 ne tient pas : une autre méthode de diffusion, à choisir selon ce que le test aura montré.

## Résultats

Rien d'essayé pour l'instant.
