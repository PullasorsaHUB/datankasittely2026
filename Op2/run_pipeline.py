# Ajaa koko putken kerran ilman Dagsterin UI:ta

from dagster import materialize

from cs2_pipeline.definitions import defs

if __name__ == "__main__":
    assets = list(defs.assets)
    result = materialize(assets)
    print("Putki onnistui!" if result.success else "Putki epäonnistui, katso virheet yltä.")
